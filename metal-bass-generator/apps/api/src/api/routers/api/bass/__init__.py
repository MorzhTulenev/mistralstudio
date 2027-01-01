from fastapi import params
from utils.mistral import caller_credentials

dependencies: tuple[params.Depends, ...] = (params.Depends(caller_credentials),)
