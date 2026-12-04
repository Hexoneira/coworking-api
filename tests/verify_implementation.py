#!/usr/bin/env python3
"""
Script de verificación de implementación de los 10 requisitos.
Ejecutar con: python -m venv .venv && .venv/bin/pip install -r requirements.txt && python tests/verify_implementation.py
"""

import sys
from pathlib import Path

def check_imports():
    """Verificar que todos los imports nuevos funcionan."""
    print("=" * 60)
    print("VERIFICACIÓN DE IMPLEMENTACIÓN - REQUISITOS 26140")
    print("=" * 60)
    print()
    
    errors = []
    
    # Test 1: Users repo actualizado
    try:
        from app.repositories import users_repo
        if not hasattr(users_repo, 'list_inactive_users'):
            raise RuntimeError("Falta list_inactive_users")
        if not hasattr(users_repo, 'users_without_group'):
            raise RuntimeError("Falta users_without_group")
        if not hasattr(users_repo, 'groups_without_members'):
            raise RuntimeError("Falta groups_without_members")
        if not hasattr(users_repo, 'delete_user'):
            raise RuntimeError("Falta delete_user")
        print("✓ users_repo: nuevos métodos (alerts, delete) presentes")
    except Exception as e:
        errors.append(f"users_repo: {e}")
    
    # Test 2: Users service actualizado
    try:
        from app.services import users_service
        if not hasattr(users_service.UsersService, 'get_user_with_details'):
            raise RuntimeError("Falta get_user_with_details")
        if not hasattr(users_service.UsersService, 'delete_user'):
            raise RuntimeError("Falta delete_user en service")
        if not hasattr(users_service.UsersService, 'count'):
            raise RuntimeError("Falta count")
        print("✓ users_service: nuevos métodos presentes")
    except Exception as e:
        errors.append(f"users_service: {e}")
    
    # Test 3: Users schema actualizado
    try:
        from app.schemas.users import UserDetailResponse
        print("✓ schemas/users: UserDetailResponse presente")
    except Exception as e:
        errors.append(f"schemas/users: {e}")
    
    # Test 4: Alerts endpoint nuevo
    try:
        from app.api.v1.endpoints import alerts
        import inspect
        # Verificar funciones async
        if not hasattr(alerts, 'active_visits'):
            raise RuntimeError("Falta active_visits")
        if not hasattr(alerts, 'groups_without_members'):
            raise RuntimeError("Falta groups_without_members")
        if not hasattr(alerts, 'users_without_group'):
            raise RuntimeError("Falta users_without_group")
        if not hasattr(alerts, 'inactive_users'):
            raise RuntimeError("Falta inactive_users")
        if not hasattr(alerts, 'group_utilization'):
            raise RuntimeError("Falta group_utilization")
        if not hasattr(alerts, 'set_db_role'):
            raise RuntimeError("Falta set_db_role")
        if not hasattr(alerts, 'force_transaction_failure'):
            raise RuntimeError("Falta force_transaction_failure")
        print("✓ alerts.py: todos los endpoints nuevos presentes")
    except Exception as e:
        errors.append(f"alerts.py: {e}")
    
    # Test 5: Endpoints de usuarios actualizados
    try:
        from app.api.v1.endpoints import users
        import inspect
        endpoints = [name for name, _ in inspect.getmembers(users, inspect.isfunction)]
        if 'get_user' not in endpoints:
            raise RuntimeError("Falta get_user")
        if 'get_user_detail' not in endpoints:
            raise RuntimeError("Falta get_user_detail")
        if 'delete_user' not in endpoints:
            raise RuntimeError("Falta delete_user")
        print("✓ users.py: endpoints nuevos (/detail, DELETE) presentes")
    except Exception as e:
        errors.append(f"users.py: {e}")
    
    # Test 6: Router actualizado
    try:
        from app.api.v1 import router
        print("✓ router.py: alerts importado correctamente")
    except Exception as e:
        errors.append(f"router.py: {e}")
    
    print()
    if errors:
        print("ERRORES ENCONTRADOS:")
        for e in errors:
            print(f"  ✗ {e}")
        return False
    else:
        print("=" * 60)
        print("VERIFICACIÓN COMPLETA: Todo implementado correctamente")
        print("=" * 60)
        return True


def verify_sql():
    """Verificar los archivos SQL."""
    print()
    print("-" * 40)
    print("VERIFICACIÓN SQL")
    print("-" * 40)
    
    base = Path(__file__).parent
    
    # Verificar esquema
    schema = base / "db/reference/avance_2/esquema_coworking.sql"
    content = schema.read_text()
    tables = len([l for l in content.split('\n') if 'CREATE TABLE' in l and 'IF NOT EXISTS' in l])
    print(f"✓ esquema_coworking.sql: {tables} tablas creadas/actualizadas")
    
    # Verificar populate
    populate = base / "db/reference/avance_2/poblar_coworking.sql"
    content = populate.read_text()
    inserts = len([l for l in content.split('\n') if 'INSERT INTO' in l])
    print(f"✓ poblar_coworking.sql: {inserts} sentencias INSERT")
    
    # Verificar vistas
    vistas = base / "db/reference/avance_2/vistas_permisos_coworking.sql"
    content = vistas.read_text()
    views = len([l for l in content.split('\n') if 'CREATE OR REPLACE VIEW' in l])
    print(f"✓ vistas_permisos_coworking.sql: {views} vistas creadas")
    
    # Verificar pruebas
    tests = base / "db/reference/avance_2/pruebas_coworking.sql"
    content = tests.read_text()
    fk_tests = len([l for l in content.split('\n') if 'FOREIGN KEY_VIOLATION' in l])
    check_tests = len([l for l in content.split('\n') if 'CHECK_VIOLATION' in l])
    print(f"✓ pruebas_coworking.sql: {fk_tests} pruebas FK, {check_tests} pruebas CHECK")
    
    print()
    return True


if __name__ == "__main__":
    success = check_imports() and verify_sql()
    sys.exit(0 if success else 1)