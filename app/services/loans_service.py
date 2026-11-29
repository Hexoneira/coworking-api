from __future__ import annotations
from datetime import datetime
from uuid import uuid4
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from app.core.problem import AppError
from app.core.rbac import can_manage_group, is_global_admin
from app.models.tables import Elemento, Prestamo, Usuario
from app.schemas.loans import CreateLoanRequest, Loan, ReturnLoanRequest

LOAN_STATUS={'EP01':'RETURNED','EP02':'ACTIVE','EP03':'DAMAGED','EP04':'LOST','EP05':'CANCELLED'}
LOAN_STATUS_ID={v:k for k,v in LOAN_STATUS.items()}

class LoansService:
    def __init__(self, db: Session): self.db=db

    def _to_schema(self, p: Prestamo) -> Loan:
        e=self.db.get(Elemento, p.id_elemento)
        u=self.db.get(Usuario, p.id_usuario_solicitante)
        owner=e.id_grupo_trabajo if e else ''
        borrower_group=u.grupo_trabajo_id_grupo if u else ''
        kind='INTERNAL' if owner==borrower_group else 'EXTERNAL'
        return Loan(id=p.id_prestamo,objectId=p.id_elemento,objectName=e.nombre if e else p.id_elemento,ownerGroupId=owner,borrowerId=p.id_usuario_solicitante,borrowerGroupId=borrower_group,loanKind=kind,startedAt=p.fecha_prestamo,dueAt=p.devolucion_esperada,returnedAt=p.devolucion_real,status=LOAN_STATUS.get(p.id_estado_prestamo,p.id_estado_prestamo))

    def list_loans(self, actor, borrower_user_id=None):
        stmt=select(Prestamo)
        if borrower_user_id: stmt=stmt.where(Prestamo.id_usuario_solicitante==borrower_user_id)
        rows=self.db.execute(stmt.order_by(Prestamo.fecha_prestamo.desc())).scalars().all()
        out=[]
        for p in rows:
            loan=self._to_schema(p)
            if is_global_admin(actor) or actor.codigo==p.id_usuario_solicitante or can_manage_group(actor, loan.ownerGroupId, self.db):
                out.append(loan)
        return out

    def create(self, actor, payload: CreateLoanRequest):
        e=self.db.get(Elemento, payload.objectId)
        if not e: raise AppError(404,'Not Found','Objeto no encontrado','NOT_FOUND')
        # lock user and object in deterministic order
        keys=sorted([f"coworking:user:{actor.codigo}", f"coworking:object:{payload.objectId}"])
        for k in keys: self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k,0))"), {'k':k})
        # object availability
        if e.id_estado_elemento!='EELE01':
            raise AppError(409,'Conflict','Objeto no disponible','OBJECT_UNAVAILABLE')
        count=self.db.execute(text('''SELECT COUNT(*) FROM "Prestamo" WHERE id_usuario_solicitante=:u AND id_estado_prestamo='EP02' AND devolucion_real IS NULL'''), {'u':actor.codigo}).scalar() or 0
        if count>=3:
            raise AppError(409,'Conflict','Límite de préstamos alcanzado','LOAN_LIMIT_EXCEEDED')
        open_obj=self.db.execute(text('''SELECT 1 FROM "Prestamo" WHERE id_elemento=:o AND id_estado_prestamo='EP02' AND devolucion_real IS NULL LIMIT 1'''), {'o':payload.objectId}).first()
        if open_obj:
            raise AppError(409,'Conflict','Objeto ya prestado','OBJECT_UNAVAILABLE')
        pid=f"P-{uuid4().hex[:12].upper()}"
        p=Prestamo(id_prestamo=pid, fecha_prestamo=datetime.utcnow(), devolucion_esperada=payload.dueAt.replace(tzinfo=None), devolucion_real=None, id_usuario_solicitante=actor.codigo, id_elemento=payload.objectId, id_estado_prestamo='EP02')
        e.id_estado_elemento='EELE02'
        self.db.add(p); self.db.add(e); self.db.flush()
        return self._to_schema(p)

    def get(self, actor, loan_id: str):
        p=self.db.get(Prestamo, loan_id)
        if not p: raise AppError(404,'Not Found','Préstamo no encontrado','NOT_FOUND')
        loan=self._to_schema(p)
        if not (is_global_admin(actor) or actor.codigo==p.id_usuario_solicitante or can_manage_group(actor, loan.ownerGroupId, self.db)):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        return loan

    def return_loan(self, actor, loan_id: str, payload: ReturnLoanRequest):
        p=self.db.get(Prestamo, loan_id)
        if not p: raise AppError(404,'Not Found','Préstamo no encontrado','NOT_FOUND')
        loan=self._to_schema(p)
        if not (is_global_admin(actor) or can_manage_group(actor, loan.ownerGroupId, self.db)):
            raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        keys=sorted([f"coworking:user:{p.id_usuario_solicitante}", f"coworking:object:{p.id_elemento}"])
        for k in keys: self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:k,0))"), {'k':k})
        if p.id_estado_prestamo!='EP02':
            raise AppError(409,'Conflict','Préstamo no activo','CONFLICT')
        outcome=payload.outcome
        status={'RETURNED_OK':'EP01','RETURNED_DAMAGED':'EP03','LOST':'EP04'}.get(outcome)
        if not status: raise AppError(400,'Validation Error','Outcome inválido','VALIDATION_ERROR')
        p.id_estado_prestamo=status
        p.devolucion_real=datetime.utcnow()
        e=self.db.get(Elemento,p.id_elemento)
        if e:
            e.id_estado_elemento='EELE01' if outcome=='RETURNED_OK' else ('EELE03' if outcome=='RETURNED_DAMAGED' else 'EELE05')
            self.db.add(e)
        self.db.add(p); self.db.flush()
        return self._to_schema(p)

    def cancel(self, actor, loan_id: str):
        if not is_global_admin(actor): raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        p=self.db.get(Prestamo, loan_id)
        if not p: raise AppError(404,'Not Found','Préstamo no encontrado','NOT_FOUND')
        p.id_estado_prestamo='EP05'; p.devolucion_real=p.devolucion_real or datetime.utcnow()
        e=self.db.get(Elemento,p.id_elemento)
        if e and e.id_estado_elemento=='EELE02': e.id_estado_elemento='EELE01'; self.db.add(e)
        self.db.add(p); self.db.flush(); return self._to_schema(p)
