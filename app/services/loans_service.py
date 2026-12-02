from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from app.core.problem import AppError
from app.core.rbac import can_manage_group, is_global_admin
from app.db.connection import lock_key
from app.repositories import access_repo, inventory_repo, loans_repo
from app.schemas.loans import CreateLoanRequest, Loan, ReturnLoanRequest

LOAN_STATUS = {'EP01': 'RETURNED', 'EP02': 'ACTIVE', 'EP03': 'DAMAGED', 'EP04': 'LOST', 'EP05': 'CANCELLED'}


class LoansService:
    def __init__(self, db):
        self.db = db

    def _to_schema(self, p: dict) -> Loan:
        owner = p.get("elemento_grupo") or ''
        borrower_group = p.get("solicitante_grupo") or ''
        kind = 'INTERNAL' if owner == borrower_group else 'EXTERNAL'
        return Loan(
            id=p["id_prestamo"],
            objectId=p["id_elemento"],
            objectName=p.get("elemento_nombre") or p["id_elemento"],
            ownerGroupId=owner,
            borrowerId=p["id_usuario_solicitante"],
            borrowerGroupId=borrower_group,
            loanKind=kind,
            startedAt=p["fecha_prestamo"],
            dueAt=p["devolucion_esperada"],
            returnedAt=p["devolucion_real"],
            status=LOAN_STATUS.get(p["id_estado_prestamo"], p["id_estado_prestamo"]),
        )

    def list_loans(self, actor, borrower_user_id=None, owner_group_id=None, status=None, open=False):
        status_id = {v: k for k, v in LOAN_STATUS.items()}.get(status, status) if status else None
        rows = loans_repo.list_loans(self.db, borrower_user_id=borrower_user_id, owner_group_id=owner_group_id, status_id=status_id, open=open)
        out = []
        for p in rows:
            loan = self._to_schema(p)
            if is_global_admin(actor) or actor["codigo"] == p["id_usuario_solicitante"] or can_manage_group(actor, loan.ownerGroupId, self.db):
                out.append(loan)
        return out

    def create(self, actor, payload: CreateLoanRequest):
        e = inventory_repo.get_object(self.db, payload.objectId)
        if not e:
            raise AppError(404, 'Not Found', 'Objeto no encontrado', 'NOT_FOUND')
        keys = sorted([f"coworking:user:{actor['codigo']}", f"coworking:object:{payload.objectId}"])
        for k in keys:
            lock_key(self.db, k)
        if access_repo.any_active_sanction_of_user(self.db, actor["codigo"]):
            raise AppError(403, 'Forbidden', 'Amonestación activa bloquea préstamos', 'ACTIVE_SANCTION')
        if e["id_estado_elemento"] != 'EELE01':
            raise AppError(409, 'Conflict', 'Objeto no disponible', 'OBJECT_UNAVAILABLE')
        if loans_repo.count_open_loans_of_user(self.db, actor["codigo"]) >= 3:
            raise AppError(409, 'Conflict', 'Límite de préstamos alcanzado', 'LOAN_LIMIT_EXCEEDED')
        if loans_repo.open_loan_of_object(self.db, payload.objectId):
            raise AppError(409, 'Conflict', 'Objeto ya prestado', 'OBJECT_UNAVAILABLE')
        pid = f"P-{uuid4().hex[:12].upper()}"
        e["id_estado_elemento"] = 'EELE02'
        inventory_repo.update_object(self.db, e)
        row = loans_repo.insert_loan(self.db, {
            "id_prestamo": pid,
            "fecha_prestamo": datetime.utcnow(),
            "devolucion_esperada": payload.dueAt.replace(tzinfo=None),
            "devolucion_real": None,
            "id_usuario_solicitante": actor["codigo"],
            "id_elemento": payload.objectId,
            "id_estado_prestamo": 'EP02',
        })
        return self._to_schema(row)

    def get(self, actor, loan_id: str):
        p = loans_repo.get_loan(self.db, loan_id)
        if not p:
            raise AppError(404, 'Not Found', 'Préstamo no encontrado', 'NOT_FOUND')
        loan = self._to_schema(p)
        if not (is_global_admin(actor) or actor["codigo"] == p["id_usuario_solicitante"] or can_manage_group(actor, loan.ownerGroupId, self.db)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        return loan

    def return_loan(self, actor, loan_id: str, payload: ReturnLoanRequest):
        p = loans_repo.get_loan(self.db, loan_id)
        if not p:
            raise AppError(404, 'Not Found', 'Préstamo no encontrado', 'NOT_FOUND')
        loan = self._to_schema(p)
        if not (is_global_admin(actor) or can_manage_group(actor, loan.ownerGroupId, self.db)):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        keys = sorted([f"coworking:user:{p['id_usuario_solicitante']}", f"coworking:object:{p['id_elemento']}"])
        for k in keys:
            lock_key(self.db, k)
        if p["id_estado_prestamo"] != 'EP02':
            raise AppError(409, 'Conflict', 'Préstamo no activo', 'CONFLICT')
        outcome = payload.outcome
        status = {'RETURNED': 'EP01', 'RETURNED_OK': 'EP01', 'DAMAGED': 'EP03', 'RETURNED_DAMAGED': 'EP03', 'LOST': 'EP04'}.get(outcome)
        if not status:
            raise AppError(400, 'Validation Error', 'Outcome inválido', 'VALIDATION_ERROR')
        p["id_estado_prestamo"] = status
        p["devolucion_real"] = datetime.utcnow()
        row = loans_repo.update_loan(self.db, p)
        e = inventory_repo.get_object(self.db, p["id_elemento"])
        if e:
            e["id_estado_elemento"] = 'EELE01' if outcome in ('RETURNED', 'RETURNED_OK') else ('EELE03' if outcome in ('DAMAGED', 'RETURNED_DAMAGED') else 'EELE05')
            inventory_repo.update_object(self.db, e)
        return self._to_schema(row)

    def cancel(self, actor, loan_id: str):
        if not is_global_admin(actor):
            raise AppError(403, 'Forbidden', 'No autorizado', 'FORBIDDEN')
        p = loans_repo.get_loan(self.db, loan_id)
        if not p:
            raise AppError(404, 'Not Found', 'Préstamo no encontrado', 'NOT_FOUND')
        p["id_estado_prestamo"] = 'EP05'
        p["devolucion_real"] = p["devolucion_real"] or datetime.utcnow()
        row = loans_repo.update_loan(self.db, p)
        e = inventory_repo.get_object(self.db, p["id_elemento"])
        if e and e["id_estado_elemento"] == 'EELE02':
            e["id_estado_elemento"] = 'EELE01'
            inventory_repo.update_object(self.db, e)
        return self._to_schema(row)
