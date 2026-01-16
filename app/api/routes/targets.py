from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session
from typing import List

from app.api.dependencies import get_db
from app.models import Target
from app.schemas import TargetCreate, TargetUpdate, TargetResponse

router = APIRouter(
    prefix="/targets",
    tags=["targets"],
)


@router.post("/", response_model=TargetResponse, status_code=status.HTTP_201_CREATED)
def create_target(target: TargetCreate, db: Session = Depends(get_db)):
    """Create a new target."""
    db_target = Target(
        name=target.name,
        url=str(target.url),  # Convert HttpUrl to string
        method=target.method,
        headers=target.headers,
        body_template=target.body_template,
        description=target.description,
    )
    db.add(db_target)
    db.commit()
    db.refresh(db_target)
    return db_target


@router.get("/", response_model=List[TargetResponse])
def get_targets(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Get all targets."""
    targets = db.query(Target).offset(skip).limit(limit).all()
    return targets


@router.get("/{target_id}", response_model=TargetResponse)
def get_target(target_id: int, db: Session = Depends(get_db)):
    """Get a specific target by ID."""
    target = db.query(Target).filter(Target.id == target_id).first()
    if target is None:
        raise HTTPException(status_code=404, detail="Target not found")
    return target


@router.put("/{target_id}", response_model=TargetResponse)
def update_target(target_id: int, target: TargetUpdate, db: Session = Depends(get_db)):
    """Update a target."""
    db_target = db.query(Target).filter(Target.id == target_id).first()
    if db_target is None:
        raise HTTPException(status_code=404, detail="Target not found")
    
    update_data = target.model_dump(exclude_unset=True)
    
    # Convert HttpUrl to string if present
    if "url" in update_data and update_data["url"]:
        update_data["url"] = str(update_data["url"])
    
    for key, value in update_data.items():
        setattr(db_target, key, value)
    
    db.commit()
    db.refresh(db_target)
    return db_target


@router.delete("/{target_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_target(target_id: int, db: Session = Depends(get_db)):
    """Delete a target."""
    db_target = db.query(Target).filter(Target.id == target_id).first()
    if db_target is None:
        raise HTTPException(status_code=404, detail="Target not found")
    
    db.delete(db_target)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)