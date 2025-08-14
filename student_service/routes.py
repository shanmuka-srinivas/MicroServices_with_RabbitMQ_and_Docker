from fastapi import FastAPI, Depends
from starlette.middleware.cors import CORSMiddleware
from gateway import rpc_client
from student_service.utils import jwt_validation

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.post('/student', tags=['Student Service'])
async def get_student_data(payload: dict = Depends(jwt_validation)):
    request_json = {
        'user_name': payload['name'],
        'user_email': payload['email'],
        'user_id': payload['id']
    }
    student_rpc = rpc_client.StudentRpcClient()
    response = student_rpc.call(request_json)
    return response