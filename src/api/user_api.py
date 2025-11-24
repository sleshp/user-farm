import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from src.database import get_session
from src.dependencies import get_current_user
from src.exceptions import UserAlreadyLockedError, UserNotFoundError
from src.schemas.user_schema import UserCreateSchema, UserReadSchema, TokenSchema
from src.services.user_service import UserService

user_router = APIRouter(prefix="/api/users", tags=["users"])


@user_router.get("/", response_model=list[UserReadSchema])
async def get_users(session: AsyncSession = Depends(get_session), current_user=Depends(get_current_user)):
    return await UserService.get_all_users(session)


@user_router.post(
    "/", response_model=UserReadSchema, status_code=status.HTTP_201_CREATED
)
async def create_user(
    user: UserCreateSchema, session: AsyncSession = Depends(get_session)
):
    return await UserService.create_user(session, user)


@user_router.patch("/{user_id}/lock", response_model=UserReadSchema)
async def lock_user(user_id: uuid.UUID, session: AsyncSession = Depends(get_session), current_user=Depends(get_current_user)):
    try:
        return await UserService.lock_user(session, user_id)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    except UserAlreadyLockedError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="User is already locked"
        )


@user_router.patch("/{user_id}/unlock", response_model=UserReadSchema)
async def unlock_user(user_id: uuid.UUID, session: AsyncSession = Depends(get_session), current_user=Depends(get_current_user)):
    try:
        return await UserService.unlock_user(session, user_id)
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )


@user_router.post("/login", response_model=TokenSchema)
async def login_user(response: Response, creds: OAuth2PasswordRequestForm = Depends(), session: AsyncSession = Depends(get_session)):
    user = await UserService.get_user_by_email(session, creds.username)
    if user and UserService.verify_password(creds.password, user.password):
        access_token = UserService.create_access_token(data={"sub": str(user.id)})
        response.set_cookie("access_token", access_token)
        return {"access_token": access_token, "token_type": "bearer"}
    else:
        raise HTTPException(status_code=401, detail="Incorrect email or password")


@user_router.get("/me", response_model=UserReadSchema)
async def me(current_user=Depends(get_current_user)):
    return current_user

