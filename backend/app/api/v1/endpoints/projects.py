"""Multi-File Project Management & Learning Progress API Endpoints."""

from typing import Dict, List, Optional
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field
from app.db import sqlite_store

router = APIRouter()


class ProjectCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str = ""
    files: Optional[Dict[str, str]] = None


class FileSaveRequest(BaseModel):
    path: str = Field(..., min_length=1, max_length=255)
    content: str = ""


class FileRenameRequest(BaseModel):
    old_path: str = Field(..., min_length=1, max_length=255)
    new_path: str = Field(..., min_length=1, max_length=255)


class LearningProgressRequest(BaseModel):
    topic_id: str = Field(..., min_length=1, max_length=100)
    completed: bool = True


@router.get("", summary="List Projects")
async def list_projects():
    return {"projects": sqlite_store.list_projects()}


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create Project")
async def create_project(req: ProjectCreateRequest):
    try:
        return sqlite_store.create_project(req.name, req.description, req.files)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not create project: {exc}")


@router.get("/learning/progress", summary="Get Learning Progress")
async def get_learning_progress():
    return {"completed_topics": sqlite_store.get_learning_progress()}


@router.post("/learning/progress", summary="Update Learning Progress")
async def update_learning_progress(req: LearningProgressRequest):
    topics = sqlite_store.set_learning_topic_completed(req.topic_id, req.completed)
    return {"completed_topics": topics}


@router.get("/{project_id}", summary="Get Project with Files")
async def get_project(project_id: int):
    proj = sqlite_store.get_project(project_id)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return proj


@router.put("/{project_id}/files", summary="Create or Save Project File")
async def save_project_file(project_id: int, req: FileSaveRequest):
    if not sqlite_store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found")
    clean_path = req.path.strip().lstrip("/")
    if ".." in clean_path:
        raise HTTPException(status_code=400, detail="Invalid file path")
    return sqlite_store.upsert_project_file(project_id, clean_path, req.content)


@router.patch("/{project_id}/files/rename", summary="Rename Project File")
async def rename_project_file(project_id: int, req: FileRenameRequest):
    if ".." in req.new_path or ".." in req.old_path:
        raise HTTPException(status_code=400, detail="Invalid file path")
    updated = sqlite_store.rename_project_file(project_id, req.old_path.strip("/"), req.new_path.strip("/"))
    if not updated:
        raise HTTPException(status_code=404, detail="File not found")
    return updated


@router.delete("/{project_id}/files", summary="Delete Project File")
async def delete_project_file(project_id: int, path: str):
    ok = sqlite_store.delete_project_file(project_id, path.strip("/"))
    if not ok:
        raise HTTPException(status_code=404, detail="File not found")
    return {"deleted": True, "path": path}
