from __future__ import annotations
from datetime import datetime
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.problem import AppError
from app.core.rbac import is_global_admin, can_manage_group
from app.models.tables import CategoriaObjeto, Elemento, EstadoElemento, HistorialEstadoObjeto

OBJ_STATUS_MAP={'EELE01':'AVAILABLE','EELE02':'BORROWED','EELE03':'MAINTENANCE','EELE04':'RESERVED','EELE05':'RETIRED'}
OBJ_STATUS_ID={v:k for k,v in OBJ_STATUS_MAP.items()}

def cat_to_schema(c: CategoriaObjeto):
    from app.schemas.inventory import Category
    return Category(id=c.id_categoria,name=c.nombre,description=c.descripcion)

def obj_to_schema(e: Elemento):
    from app.schemas.inventory import Object
    return Object(id=e.id_elemento,name=e.nombre,serial=e.nro_serie,categoryId=e.id_categoria,ownerGroupId=e.id_grupo_trabajo,allowsExternalLoan=bool(e.permite_prestamo_externo),estimatedValue=float(e.valor_estimado),status=OBJ_STATUS_MAP.get(e.id_estado_elemento,e.id_estado_elemento))

class InventoryService:
    def __init__(self, db: Session): self.db=db
    def list_categories(self):
        return [cat_to_schema(c) for c in self.db.execute(select(CategoriaObjeto).order_by(CategoriaObjeto.id_categoria)).scalars().all()]
    def create_category(self, actor, payload):
        if not is_global_admin(actor): raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        c=CategoriaObjeto(id_categoria=f"C-{uuid4().hex[:8].upper()}", nombre=payload.name, descripcion=payload.description)
        self.db.add(c); self.db.flush(); return cat_to_schema(c)
    def patch_category(self, actor, category_id, payload):
        if not is_global_admin(actor): raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        c=self.db.get(CategoriaObjeto, category_id)
        if not c: raise AppError(404,'Not Found','Categoría no encontrada','NOT_FOUND')
        if payload.name is not None: c.nombre=payload.name
        if payload.description is not None: c.descripcion=payload.description
        self.db.add(c); self.db.flush(); return cat_to_schema(c)
    def list_objects(self, category_id=None, owner_group_id=None, status=None):
        stmt=select(Elemento)
        if category_id: stmt=stmt.where(Elemento.id_categoria==category_id)
        if owner_group_id: stmt=stmt.where(Elemento.id_grupo_trabajo==owner_group_id)
        rows=self.db.execute(stmt).scalars().all()
        out=[obj_to_schema(e) for e in rows]
        if status: out=[o for o in out if o.status==status]
        return out
    def create_object(self, actor, group_id, payload):
        if not can_manage_group(actor, group_id, self.db): raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        oid=f"E-{uuid4().hex[:8].upper()}"
        e=Elemento(id_elemento=oid,nombre=payload.name,nro_serie=payload.serial,permite_prestamo_externo=bool(payload.allowsExternalLoan),valor_estimado=payload.estimatedValue,id_categoria=payload.categoryId,id_grupo_trabajo=group_id,id_estado_elemento=OBJ_STATUS_ID.get(payload.status,'EELE01'))
        self.db.add(e)
        self.db.add(HistorialEstadoObjeto(id_historial=f"HOBJ-{uuid4().hex[:10]}", id_objeto=oid, fecha_cambio=datetime.utcnow(), estado_anterior='-', nuevo_estado=e.id_estado_elemento, observaciones='created', id_usuario_reporta=actor.codigo))
        self.db.flush(); return obj_to_schema(e)
    def get_object(self, object_id):
        e=self.db.get(Elemento, object_id)
        if not e: raise AppError(404,'Not Found','Objeto no encontrado','NOT_FOUND')
        return obj_to_schema(e)
    def patch_object(self, actor, object_id, payload):
        e=self.db.get(Elemento, object_id)
        if not e: raise AppError(404,'Not Found','Objeto no encontrado','NOT_FOUND')
        if not can_manage_group(actor, e.id_grupo_trabajo, self.db): raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        if payload.name is not None: e.nombre=payload.name
        if payload.serial is not None: e.nro_serie=payload.serial
        if payload.categoryId is not None: e.id_categoria=payload.categoryId
        if payload.allowsExternalLoan is not None: e.permite_prestamo_externo=bool(payload.allowsExternalLoan)
        if payload.estimatedValue is not None: e.valor_estimado=payload.estimatedValue
        self.db.add(e); self.db.flush(); return obj_to_schema(e)
    def change_status(self, actor, object_id, payload):
        e=self.db.get(Elemento, object_id)
        if not e: raise AppError(404,'Not Found','Objeto no encontrado','NOT_FOUND')
        if not can_manage_group(actor, e.id_grupo_trabajo, self.db): raise AppError(403,'Forbidden','No autorizado','FORBIDDEN')
        prev=e.id_estado_elemento
        e.id_estado_elemento=OBJ_STATUS_ID.get(payload.status,payload.status)
        self.db.add(e)
        self.db.add(HistorialEstadoObjeto(id_historial=f"HOBJ-{uuid4().hex[:10]}", id_objeto=object_id, fecha_cambio=datetime.utcnow(), estado_anterior=prev, nuevo_estado=e.id_estado_elemento, observaciones=payload.reason, id_usuario_reporta=actor.codigo))
        self.db.flush(); return obj_to_schema(e)
    def history(self, actor, object_id):
        e=self.db.get(Elemento, object_id)
        if not e: raise AppError(404,'Not Found','Objeto no encontrado','NOT_FOUND')
        rows=self.db.execute(select(HistorialEstadoObjeto).where(HistorialEstadoObjeto.id_objeto==object_id).order_by(HistorialEstadoObjeto.fecha_cambio.desc())).scalars().all()
        from app.schemas.inventory import ObjectHistoryEntry
        return [ObjectHistoryEntry(id=r.id_historial,objectId=r.id_objeto,changedAt=r.fecha_cambio,previousStatus=OBJ_STATUS_MAP.get(r.estado_anterior,r.estado_anterior),newStatus=OBJ_STATUS_MAP.get(r.nuevo_estado,r.nuevo_estado),observations=r.observaciones,reportedBy=r.id_usuario_reporta) for r in rows]
