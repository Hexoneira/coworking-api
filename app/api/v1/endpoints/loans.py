from fastapi import APIRouter, Depends, Request
from app.core.auth import get_current_user, require_csrf
from app.core.idempotency import begin_idempotent_request, store_idempotent_response, idempotent_replay
from app.core.pagination import paginate
from app.db.connection import get_db
from app.schemas.common import PaginatedResponse
from app.schemas.loans import CreateLoanRequest, Loan, ReturnLoanRequest
from app.services.loans_service import LoansService
router=APIRouter()

@router.get('/loans', response_model=PaginatedResponse[Loan])
async def list_loans(page:int=1,pageSize:int=20,borrowerId:str|None=None,ownerGroupId:str|None=None,status:str|None=None,open:bool=False,db = Depends(get_db),user=Depends(get_current_user)):
    borrower = user["codigo"] if borrowerId == "me" else borrowerId
    items=LoansService(db).list_loans(user, borrower_user_id=borrower, owner_group_id=ownerGroupId, status=status, open=open)
    return paginate([i.model_dump() for i in items],page,pageSize)

@router.post('/loans', response_model=Loan, status_code=201)
async def create_loan(request:Request,payload:CreateLoanRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    cached=await begin_idempotent_request(request,user["codigo"],'POST:/loans')
    if cached and cached.get('status')=='done': return idempotent_replay(cached['payload'], cached.get('status_code', 200))
    body=LoansService(db).create(user,payload).model_dump(); await store_idempotent_response(request,201,body); return body

@router.get('/loans/{loanId}', response_model=Loan)
async def get_loan(loanId:str,db = Depends(get_db),user=Depends(get_current_user)):
    return LoansService(db).get(user,loanId)

@router.post('/loans/{loanId}/return', response_model=Loan)
async def return_loan(request:Request,loanId:str,payload:ReturnLoanRequest,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    cached=await begin_idempotent_request(request,user["codigo"],f'POST:/loans/{loanId}/return')
    if cached and cached.get('status')=='done': return idempotent_replay(cached['payload'], cached.get('status_code', 200))
    body=LoansService(db).return_loan(user,loanId,payload).model_dump(); await store_idempotent_response(request,200,body); return body

@router.post('/loans/{loanId}/cancel', response_model=Loan)
async def cancel_loan(loanId:str,db = Depends(get_db),user=Depends(get_current_user),_=Depends(require_csrf)):
    return LoansService(db).cancel(user,loanId)
