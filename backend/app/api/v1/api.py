from fastapi import APIRouter
from app.api.v1.endpoints import (
    health,
    lexer,
    parser,
    semantic,
    ir,
    optimization,
    codegen,
    vm,
    ai,
    history,
    projects,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(lexer.router, prefix="/lexer", tags=["Lexer"])
api_router.include_router(parser.router, prefix="/parser", tags=["Parser"])
api_router.include_router(semantic.router, prefix="/semantic", tags=["Semantic"])
api_router.include_router(ir.router, prefix="/ir", tags=["Intermediate Representation"])
api_router.include_router(optimization.router, prefix="/optimization", tags=["Optimization"])
api_router.include_router(codegen.router, prefix="/codegen", tags=["Code Generation"])
api_router.include_router(vm.router, prefix="/vm", tags=["Execution Engine"])
api_router.include_router(ai.router, prefix="/ai", tags=["AI Error Analysis"])
api_router.include_router(history.router, prefix="/history", tags=["Session & Fix History"])
api_router.include_router(projects.router, prefix="/projects", tags=["Multi-File Projects"])
