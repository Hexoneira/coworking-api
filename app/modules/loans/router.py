from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.core.response import success_response
from app.db.session import get_db
from app.modules.loans.schemas import LoanRequest
from app.modules.loans.service import LoansService

router = APIRouter(prefix="/api/loan", tags=["loans"])


@router.post("/request", status_code=status.HTTP_201_CREATED)
def request_loan(payload: LoanRequest, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    data = LoansService(db).request_loan(current_user.codigo, payload)
    return success_response("Préstamo solicitado exitosamente", data)


@router.post("/{loan_id}/return")
def return_loan(loan_id: str, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    data = LoansService(db).return_loan(loan_id, current_user.codigo)
    return success_response("Préstamo devuelto exitosamente", data)


@router.get("/my-loans")
def my_loans(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    data = LoansService(db).my_loans(current_user.codigo)
    return success_response("Préstamos obtenidos", data)
