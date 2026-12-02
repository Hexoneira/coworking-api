-- =====================================================================
-- POBLAR COWORKING - DATOS DE PRUEBA
-- Grupo: GLUD (Coworking)
-- Universidad Distrital Francisco José de Caldas
-- =====================================================================

-- =====================================================================
-- TIPOS Y ESTADOS BASE (tablas de catálogo)
-- =====================================================================

-- 5 filas en TipoLinea1
INSERT INTO "TipoLinea1" ("id_tipo_linea1","codigo","descripcion") VALUES
('TL01','CALLE','Calle'), ('TL02','CARRERA','Carrera'),
('TL03','AV','Avenida'), ('TL04','DG','Diagonal'), ('TL05','TR','Transversal');

-- 5 filas en TipoComplementoLinea2
INSERT INTO "TipoComplementoLinea2" ("id_tipo_complemento","codigo","descripcion") VALUES
('TCL01','TORRE','Torre'), ('TCL02','APTO','Apartamento'),
('TCL03','CASA','Casa'), ('TCL04','LOC','Local'), ('TCL05','BOD','Bodega');

-- 5 filas en Complemento
INSERT INTO "Complemento" ("id_complemento","codigo","descripcion") VALUES
('CMP01','EDIF','Edificio'), ('CMP02','BLOQ','Bloque'),
('CMP03','OFIC','Oficina'), ('CMP04','UNID','Unidad'), ('CMP05','INT','Interior');

-- 5 filas en EstadoElemento
INSERT INTO "EstadoElemento" ("id_estado","codigo","descripcion") VALUES
('EELE01','DISP','Disponible'), ('EELE02','PRES','Prestado'),
('EELE03','MANT','En mantenimiento'), ('EELE04','RES','Reservado'), ('EELE05','BAJA','Dado de baja');

-- 5 filas en EstadoReserva
INSERT INTO "EstadoReserva" ("id_estado","codigo","descripcion") VALUES
('ER01','CONF','Confirmada'), ('ER02','CANC','Cancelada'),
('ER03','PEND','Pendiente'), ('ER04','APROB','Aprobada'), ('ER05','RECHAZ','Rechazada');

-- 5 filas en EstadoPrestamo
INSERT INTO "EstadoPrestamo" ("id_estado","codigo","descripcion") VALUES
('EP01','DEV','Devuelto'), ('EP02','ACT','Activo'),
('EP03','DAN','Dañado'), ('EP04','PERD','Perdido'), ('EP05','CANC','Cancelado');

-- 5 filas en EstadoMulta
INSERT INTO "EstadoMulta" ("id_estado","codigo","descripcion") VALUES
('EM01','ACTIVA','Activa'), ('EM02','PAG','Pagada'),
('EM03','REV','En revisión'), ('EM04','ANUL','Anulada'), ('EM05','COND','Condenada');

-- 5 filas en EstadoEspacio
INSERT INTO "EstadoEspacio" ("id_estado","codigo","descripcion") VALUES
('ESE01','DISP','Disponible'), ('ESE02','RES','Reservado'),
('ESE03','MANT','En mantenimiento'), ('ESE04','OCUP','Ocupado'), ('ESE05','INACT','Inactivo');

-- =====================================================================
-- TIPOS DE ESPACIO
-- =====================================================================

-- 6 filas en TipoEspacio
INSERT INTO "TipoEspacio" ("id_tipo_espacio","codigo","descripcion") VALUES
('TE01','SALA','Sala de reuniones'), ('TE02','COW','Área de coworking'),
('TE03','AULA','Aula de capacitación'), ('TE04','AUD','Auditorio'), ('TE05','LAB','Laboratorio'),
('TE06','COC','Cocina compartida');

-- =====================================================================
-- CATEGORÍAS DE ELEMENTOS
-- =====================================================================

-- 5 filas en CategoriaObjeto
INSERT INTO "CategoriaObjeto" ("id_categoria","nombre","descripcion") VALUES
('C01','Equipos de cómputo','Portátiles y equipos'),
('C02','Audiovisuales','Proyectores y sonido'), ('C03','Mobiliario','Mesas y sillas'),
('C04','Herramientas','Herramientas manuales'), ('C05','Impresión','Impresoras y escáneres');

-- =====================================================================
-- TIPOS DE FALTA
-- =====================================================================

-- 5 filas en TipoFalta
INSERT INTO "TipoFalta" ("id_tipo_falta","codigo","descripcion") VALUES
('TF01','RETRASO','Retraso en devolución de préstamo'),
('TF02','CONDUCTA','Uso indebido de espacio o visita'),
('TF03','DANO','Daño a instalaciones'),
('TF04','PERD','Pérdida de elementos'),
('TF05','NOAUT','Acceso no autorizado');

-- =====================================================================
-- MÓDULOS Y OPERACIONES
-- =====================================================================

-- 5 filas en Modulo
INSERT INTO "Modulo" ("id_modulo","nombre","descripcion") VALUES
('MOD01','Préstamos','Gestión de préstamos de elementos'),
('MOD02','Reservas','Gestión de reservas de espacios'),
('MOD03','Visitas','Gestión de visitas e invitados'),
('MOD04','Elementos','Gestión de elementos'),
('MOD05','Incidentes','Gestión de incidentes y multas');

-- 5 filas en Operaciones
INSERT INTO "Operaciones" ("id_operacion","nombre","descripcion","id_modulo") VALUES
('OP01','Crear préstamo','Registrar un préstamo','MOD01'),
('OP02','Aprobar reserva','Aprobar una reserva de espacio','MOD02'),
('OP03','Registrar visita','Registrar ingreso de invitado','MOD03'),
('OP04','Registrar elemento','Registrar nuevo elemento','MOD04'),
('OP05','Registrar incidente','Registrar un incidente','MOD05');

-- =====================================================================
-- ROCES
-- =====================================================================

-- 5 filas en Rol
INSERT INTO "Rol" ("id_rol","nombre","descripcion") VALUES
('R01','Administrador','Administra el sistema'),
('R02','Miembro','Usuario miembro de grupo de trabajo'),
('R03','Auditor','Consulta y audita operaciones'),
('R04','Coordinador','Coordina grupos de trabajo'),
('R05','Supervisor','Supervisa operaciones');

-- =====================================================================
-- GRUPOS DE TRABAJO
-- =====================================================================

-- 5 filas en GrupoTrabajo
INSERT INTO "GrupoTrabajo" ("id_grupo","nombre","descripcion","fecha_creacion","estado_activo") VALUES
('G-AZUL','Azul','Grupo de trabajo Azul','2025-01-15 08:00:00',true),
('G-ROJO','Rojo','Grupo de trabajo Rojo','2025-01-15 08:00:00',true),
('G-VERDE','Verde','Grupo Verde de innovación','2025-02-01 08:00:00',true),
('G-AMARILLO','Amarillo','Grupo Amarillo de operaciones','2025-02-01 08:00:00',true),
('G-NARANJA','Naranja','Grupo Naranja de diseño','2025-02-01 08:00:00',true);

-- =====================================================================
-- DIRECCIONES
-- =====================================================================

-- 5 filas en DireccionPrincipal
INSERT INTO "DireccionPrincipal" ("id_direccion","numero1","numero2","numero3","id_tipo_linea1","id_complemento1","id_complemento2","id_complemento3") VALUES
('D001','Calle 45','12','34','TL01','CMP01','CMP02','CMP03'),
('D002','Av 68','24','10','TL03','CMP04','CMP05',NULL),
('D003','Dg 22','15','05','TL04','CMP04',NULL,NULL),
('D004','Tr 10','8','20','TL05',NULL,NULL,NULL),
('D005','Carrera 7','5','8','TL02','CMP01','CMP02',NULL);

-- 5 filas en Direccion
INSERT INTO "Direccion" ("id_direccion","ciudad","departamento") VALUES
('D001','Bogotá','Cundinamarca'), ('D002','Medellín','Antioquia'),
('D003','Cali','Valle del Cauca'), ('D004','Barranquilla','Atlántico'), ('D005','Cartagena','Bolívar');

-- 5 filas en DireccionComplementaria
INSERT INTO "DireccionComplementaria" ("id_complemento","id_direccion","orden","id_tipo_complemento","texto") VALUES
('DC001','D001',1,'TCL01','Torre A'), ('DC002','D001',2,'TCL02','Oficina 302'),
('DC003','D002',1,'TCL03','Casa 12'), ('DC004','D003',1,'TCL04','Local 4'), ('DC005','D004',1,'TCL05','Bodega 7');

-- =====================================================================
-- USUARIOS
-- =====================================================================

-- 8 filas en Usuario
-- Contraseña por defecto para desarrollo: "password123" (bcrypt cost 12)
-- Hashes únicos generados con passlib
INSERT INTO "Usuario" ("codigo","contrasena","nombres","apellidos","correo","totp_secret","estado_activo","id_rol","grupo_trabajo_id_grupo") VALUES
('U001','$2b$12$H.pXQvXdeQKSkMMU9WxZCOoB9OC.VHZAtuxRlB2LqhNf9S21k3H82','María','Gómez','maria.gomez@coworking.com','JBSWY3DPEHPK3PXP',true,'R02','G-AZUL'),
('U002','$2b$12$r/WJRiPQOOKBEAdfhDr.guo/sRMZ50l/5.QNx1DGyb7v.SH1vMGTO','Carlos','Pérez','carlos.perez@coworking.com','KRSXG5DSN5QXG5DS',true,'R01','G-AZUL'),
('U003','$2b$12$MphVSxHYSyqlCp5Nz0kqXOgWAlAiiB89GKY6b9L6zc0AXyyc0KUwS','Ana','Rodríguez','ana.rodriguez@coworking.com','MFRGGZDFMZTWQ2LK',true,'R03','G-ROJO'),
('U004','$2b$12$nqbNqBuFoynL7w8rhGnlcuzN8pUICfBhY1tN7l.DGZutThQxRwpe6','Pedro','López','pedro.lopez@coworking.com','PEDROSECRET123',true,'R04','G-VERDE'),
('U005','$2b$12$3W7NKEsXEtZ3KbTQpiUWmuaUCrhxNmBSIGBQMJNeIW0CxSOov2jYS','Lucía','Vargas','lucia.vargas@coworking.com','LUCIASECRET123',true,'R05','G-AMARILLO'),
('U006','$2b$12$N4GWKVu1F5aGLffKH/eVtOJjNtkSgWerT9h/BaiI99R3dIYE7uezy','Jorge','Méndez','jorge.mendez@coworking.com','JORGESECRET123',true,'R02','G-NARANJA'),
('U007','$2b$12$TW7meLo2/6gcHOK9940OkeMokqCVh4mT3CtayIxUWdK6HYRV73kMu','Sara','Ortiz','sara.ortiz@coworking.com','SARASECRET123',false,'R03','G-NARANJA'),
('U008','$2b$12$ldppzI0JdLODBjVLQNRwDuh9E5ies8i3w3.tQOWjGVD1.CPLjTMz6','Leo','Herrera','leo.herrera@coworking.com','LEOSECRET123',true,'R01','G-AZUL');

-- =====================================================================
-- EXTERNOS (INVITADOS)
-- =====================================================================

-- 5 filas en Externo
INSERT INTO "Externo" ("codigo","nombres","apellidos","correo","telefono") VALUES
('X001','Rogelio','Martínez','rogelio.martinez@externo.com','3001234567'),
('X002','Lucía','Fernández','lucia.f@externo.com','3002345678'),
('X003','Pedro','Suárez','pedro.s@externo.com','3003456789'),
('X004','Sofía','Ramírez','sofia.r@externo.com','3004567890'),
('X005','Diego','Torres','diego.t@externo.com','3005678901');

-- =====================================================================
-- ESPACIOS
-- =====================================================================

-- 5 filas en Espacio
INSERT INTO "Espacio" ("id_espacio","nombre","capacidad_maxima","modalidad_uso","id_tipo_espacio","id_direccion","id_estado_espacio") VALUES
('ESP01','Sala Azul',8,'Reserva','TE01','D001','ESE01'),
('ESP02','Aula Verde',20,'Reserva','TE01','D002','ESE01'),
('ESP03','Auditorio',50,'Reserva','TE04','D003','ESE01'),
('ESP04','Lab Naranja',10,'Uso libre','TE05','D004','ESE01'),
('ESP05','Cocina',6,'Uso libre','TE06','D005','ESE01');

-- =====================================================================
-- ELEMENTOS (INVENTARIO)
-- =====================================================================

-- 8 filas en Elemento
INSERT INTO "Elemento" ("id_elemento","nombre","nro_serie","permite_prestamo_externo","valor_estimado","id_categoria","id_grupo_trabajo","id_estado_elemento") VALUES
('E001','Laptop Lenovo ThinkPad','LN-2025-001',true,3500000.00,'C01','G-AZUL','EELE01'),
('E002','Proyector Epson','EP-2025-002',true,1800000.00,'C02','G-AZUL','EELE01'),
('E003','Mesa plegable','MP-2025-003',false,250000.00,'C03','G-AZUL','EELE01'),
('E004','Taladro Bosch','TB-2025-004',false,450000.00,'C04','G-VERDE','EELE01'),
('E005','Router Cisco','RC-2025-005',true,2200000.00,'C01','G-AMARILLO','EELE02'),
('E006','Impresora HP','IH-2025-006',false,900000.00,'C05','G-NARANJA','EELE01'),
('E007','Cámara IP','CI-2025-007',true,750000.00,'C02','G-ROJO','EELE03'),
('E008','Silla ergonómica','SI-2025-008',false,180000.00,'C03','G-ROJO','EELE01');

-- =====================================================================
-- MEMBROSÍAS
-- =====================================================================

-- 8 filas en Membresia_Grupo
INSERT INTO "Membresia_Grupo" ("id_codgrupo","codigo_usuario","estado","periodo") VALUES
('G-AZUL','U001','activo','2025-1'),
('G-AZUL','U002','activo','2025-1'),
('G-AZUL','U008','activo','2025-1'),
('G-ROJO','U003','activo','2025-1'),
('G-VERDE','U004','activo','2025-1'),
('G-AMARILLO','U005','activo','2025-1'),
('G-NARANJA','U006','activo','2025-1'),
('G-NARANJA','U007','inactivo','2025-1');

-- =====================================================================
-- PRÉSTAMOS
-- =====================================================================

-- 13 filas en Prestamo
INSERT INTO "Prestamo" ("id_prestamo","fecha_prestamo","devolucion_esperada","devolucion_real","id_usuario_solicitante","id_elemento","id_estado_prestamo") VALUES
('P001','2025-03-03 09:00:00','2025-03-10 09:00:00','2025-03-09 16:00:00','U001','E001','EP01'),
('P002','2025-03-15 10:00:00','2025-03-20 10:00:00',NULL,'U001','E002','EP02'),
('P003','2025-04-01 08:30:00','2025-04-05 18:00:00',NULL,'U004','E004','EP02'),
('P004','2025-04-15 09:00:00','2025-04-20 09:00:00','2025-04-21 12:00:00','U005','E005','EP01'),
('P005','2025-04-16 10:00:00','2025-04-21 10:00:00',NULL,'U006','E006','EP02'),
('P006','2025-04-17 11:00:00','2025-04-22 11:00:00','2025-04-22 18:00:00','U007','E007','EP03'),
('P007','2025-04-18 12:00:00','2025-04-23 12:00:00',NULL,'U001','E003','EP02'),
('P008','2025-04-19 13:00:00','2025-04-24 13:00:00',NULL,'U008','E008','EP02'),
('P009','2025-04-22 08:00:00','2025-04-27 08:00:00',NULL,'U001','E005','EP02'),
('P010','2025-04-22 09:00:00','2025-04-27 09:00:00',NULL,'U002','E006','EP02'),
('P011','2025-04-23 10:00:00','2025-04-28 10:00:00',NULL,'U003','E001','EP02'),
('P012','2025-04-23 11:00:00','2025-04-28 11:00:00',NULL,'U004','E002','EP02'),
('P013','2025-04-24 08:30:00','2025-04-29 08:30:00',NULL,'U005','E003','EP01');

-- =====================================================================
-- VISITAS
-- =====================================================================

-- 20 filas en Visita
INSERT INTO "Visita" ("id_invitacion","fecha_creacion","fecha_hora_ingreso","fecha_hora_salida","estado","id_usuario_anfitrion","id_externo","id_espacio") VALUES
('V001','2025-04-10 08:00:00','2025-04-10 09:15:00','2025-04-10 11:30:00','Finalizada','U001','X001','ESP01'),
('V002','2025-04-15 07:00:00','2025-04-15 09:00:00','2025-04-15 12:00:00','Finalizada','U004','X002','ESP02'),
('V003','2025-04-16 07:30:00','2025-04-16 09:15:00',NULL,'En curso','U005','X003','ESP03'),
('V004','2025-04-17 08:00:00','2025-04-17 10:00:00','2025-04-17 13:00:00','Finalizada','U006','X004','ESP04'),
('V005','2025-04-18 08:30:00','2025-04-18 11:00:00',NULL,'En curso','U001','X005','ESP05'),
('V006','2025-04-19 09:00:00','2025-04-19 14:00:00','2025-04-19 17:00:00','Finalizada','U008','X001','ESP01'),
('V007','2025-04-20 08:00:00','2025-04-20 10:30:00',NULL,'En curso','U002','X002','ESP02'),
('V008','2025-04-21 09:00:00','2025-04-21 14:00:00','2025-04-21 16:30:00','Finalizada','U003','X003','ESP03'),
('V009','2025-04-22 08:00:00','2025-04-22 09:30:00','2025-04-22 11:00:00','Finalizada','U001','X004','ESP01'),
('V010','2025-04-22 10:00:00',NULL,'2025-04-22 12:30:00','En curso','U002','X005','ESP02'),
('V011','2025-04-23 08:30:00','2025-04-23 10:00:00','2025-04-23 13:00:00','Finalizada','U003','X001','ESP03'),
('V012','2025-04-23 09:00:00',NULL,'2025-04-23 12:00:00','En curso','U004','X002','ESP04'),
('V013','2025-04-24 07:00:00','2025-04-24 09:00:00','2025-04-24 11:30:00','Finalizada','U005','X003','ESP05'),
('V014','2025-04-24 10:00:00','2025-04-24 12:30:00',NULL,'En curso','U006','X004','ESP01'),
('V015','2025-04-25 08:00:00','2025-04-25 10:00:00','2025-04-25 12:00:00','Finalizada','U007','X005','ESP02'),
('V016','2025-04-25 11:00:00',NULL,'2025-04-25 14:00:00','En curso','U008','X001','ESP03'),
('V017','2025-04-26 09:00:00','2025-04-26 11:00:00',NULL,'En curso','U001','X002','ESP04'),
('V018','2025-04-26 12:00:00','2025-04-26 14:00:00','2025-04-26 16:00:00','Finalizada','U002','X003','ESP05'),
('V019','2025-04-27 08:30:00',NULL,'2025-04-27 11:00:00','En curso','U003','X004','ESP01'),
('V020','2025-04-27 09:30:00','2025-04-27 12:00:00',NULL,'En curso','U004','X005','ESP02');

-- =====================================================================
-- RESERVAS DE ESPACIOS
-- =====================================================================

-- 16 filas en ReservaEspacio
INSERT INTO "ReservaEspacio" ("id_reserva","fecha_hora_inicio","fecha_hora_fin","id_usuario","id_espacio","id_estado_reserva") VALUES
('RES001','2025-04-10 09:00:00','2025-04-10 12:00:00','U001','ESP01','ER01'),
('RES002','2025-05-01 08:00:00','2025-05-01 10:00:00','U004','ESP02','ER03'),
('RES003','2025-05-02 09:00:00','2025-05-02 11:00:00','U005','ESP03','ER04'),
('RES004','2025-05-03 10:00:00','2025-05-03 12:00:00','U006','ESP04','ER05'),
('RES005','2025-05-04 11:00:00','2025-05-04 13:00:00','U007','ESP05','ER03'),
('RES006','2025-05-05 12:00:00','2025-05-05 14:00:00','U001','ESP01','ER04'),
('RES007','2025-04-12 14:00:00','2025-04-12 16:00:00','U002','ESP02','ER01'),
('RES008','2025-04-13 15:00:00','2025-04-13 17:00:00','U003','ESP03','ER05'),
('RES009','2025-04-22 16:00:00','2025-04-22 18:00:00','U001','ESP03','ER01'),
('RES010','2025-04-23 13:00:00','2025-04-23 15:00:00','U002','ESP04','ER03'),
('RES011','2025-04-24 14:00:00','2025-04-24 16:00:00','U003','ESP05','ER04'),
('RES012','2025-04-25 09:00:00','2025-04-25 11:00:00','U004','ESP01','ER05'),
('RES013','2025-04-25 10:00:00','2025-04-25 12:00:00','U005','ESP02','ER01'),
('RES014','2025-04-26 08:00:00','2025-04-26 10:00:00','U006','ESP03','ER03'),
('RES015','2025-04-26 11:00:00','2025-04-26 13:00:00','U007','ESP04','ER04'),
('RES016','2025-04-27 09:00:00','2025-04-27 11:00:00','U008','ESP05','ER05');

-- =====================================================================
-- INCIDENTES (AMONESTACIONES)
-- =====================================================================

-- 8 filas en Incidente
INSERT INTO "Incidente" ("id_multa","id_tipo_falta","descripcion","fecha_falta","fin_sancion","id_usuario","id_estado_multa","id_prestamo_relacionado","id_visita_relacionada","id_elemento_involucrado","id_espacio_involucrado") VALUES
('M001','TF01','Devolución tardía del elemento E003 del préstamo P003','2025-04-07 09:00:00','2025-04-14 09:00:00','U001','EM01','P003',NULL,'E003',NULL),
('M002','TF02','Ingreso de invitado Rogelio fuera de la franja autorizada','2025-04-10 09:20:00',NULL,'U001','EM02',NULL,'V001',NULL,'ESP01'),
('M003','TF03','Daño leve en mobiliario del Aula Verde','2025-05-01 09:00:00',NULL,'U004','EM03',NULL,NULL,NULL,'ESP02'),
('M004','TF04','Elemento no devuelto en el plazo','2025-05-02 10:00:00','2025-05-15 10:00:00','U005','EM01',NULL,'V003',NULL,NULL),
('M005','TF05','Acceso de invitado sin autorización','2025-05-03 11:00:00',NULL,'U006','EM02',NULL,NULL,'E006',NULL),
('M006','TF03','Ruido excesivo en Cocina','2025-05-04 12:00:00',NULL,'U007','EM03',NULL,NULL,NULL,'ESP05'),
('M007','TF01','Retraso en devolución préstamo P005','2025-05-05 14:00:00','2025-05-12 14:00:00','U005','EM01','P004',NULL,NULL,NULL),
('M008','TF02','Uso indebido del espacio laboral','2025-05-06 15:00:00',NULL,'U008','EM03',NULL,'V006',NULL,'ESP01');

-- =====================================================================
-- HISTORIAL ESTADO OBJETO
-- =====================================================================

-- 5 filas en HistorialEstadoObjeto
INSERT INTO "HistorialEstadoObjeto" ("id_historial","id_objeto","fecha_cambio","estado_anterior","nuevo_estado","observaciones","id_usuario_reporta") VALUES
('H001','E001','2025-03-01 08:00:00','EELE03','EELE01','Reparado','U002'),
('H002','E002','2025-04-10 09:00:00','EELE01','EELE02','Prestado a U001','U001'),
('H003','E003','2025-04-15 10:00:00','EELE01','EELE04','Reservado temporal','U004'),
('H004','E004','2025-04-20 11:00:00','EELE01','EELE03','Mantenimiento preventivo','U005'),
('H005','E005','2025-04-25 12:00:00','EELE02','EELE01','Devuelto','U006');

-- =====================================================================
-- ACCESO MIEMBRO
-- =====================================================================

-- 5 filas en AccesoMiembro
INSERT INTO "AccesoMiembro" ("id_acceso","codigo_usuario","fecha_hora_ingreso","fecha_hora_salida","estado") VALUES
('A001','U001','2025-04-10 07:30:00','2025-04-10 17:00:00','Cerrado'),
('A002','U002','2025-04-10 08:00:00',NULL,'Abierto'),
('A003','U003','2025-04-11 07:45:00','2025-04-11 16:30:00','Cerrado'),
('A004','U004','2025-04-12 08:15:00',NULL,'Abierto'),
('A005','U005','2025-04-12 09:00:00','2025-04-12 18:00:00','Cerrado');

-- =====================================================================
-- HISTORICO MEMBRESIA
-- =====================================================================

-- 5 filas en HistoricoMembresia
INSERT INTO "HistoricoMembresia" ("id_historico","codigo_usuario","id_grupo","id_rol","fecha_ingreso","fecha_fin","estado") VALUES
('HM001','U001','G-AZUL','R02','2025-01-15 08:00:00',NULL,'activo'),
('HM002','U002','G-AZUL','R01','2025-01-15 08:00:00',NULL,'activo'),
('HM003','U003','G-ROJO','R03','2025-02-01 08:00:00',NULL,'activo'),
('HM004','U004','G-VERDE','R04','2025-02-01 08:00:00',NULL,'activo'),
('HM005','U005','G-AMARILLO','R05','2025-02-01 08:00:00',NULL,'activo');

-- =====================================================================
-- CATÁLOGOS V1 (idempotentes)
-- =====================================================================

INSERT INTO "EstadoMulta" ("id_estado", "codigo", "descripcion")
SELECT 'EM06', 'ABIERTA', 'Abierta'
WHERE NOT EXISTS (SELECT 1 FROM "EstadoMulta" WHERE "id_estado" = 'EM06');

INSERT INTO "Rol" ("id_rol", "nombre", "descripcion")
SELECT 'R06', 'Recepción', 'Accesos, pases y ocupación'
WHERE NOT EXISTS (SELECT 1 FROM "Rol" WHERE "id_rol" = 'R06');
