"""
Announcements endpoints for the High School Management System API
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any, List, Optional
from datetime import datetime
from bson import ObjectId

from ..database import announcements_collection

router = APIRouter(
    prefix="/announcements",
    tags=["announcements"]
)


@router.get("/")
def get_announcements() -> List[Dict[str, Any]]:
    """Get all active announcements (not expired, start date passed or not set)"""
    now = datetime.now().isoformat()
    
    announcements = list(announcements_collection.find({
        "$expr": {
            "$and": [
                {"$gt": ["$expiration_date", now]},
                {
                    "$or": [
                        {"$eq": ["$start_date", None]},
                        {"$lte": ["$start_date", now]}
                    ]
                }
            ]
        }
    }).sort("created_at", -1))
    
    # Convert ObjectId to string for JSON serialization
    for announcement in announcements:
        announcement["id"] = str(announcement["_id"])
        del announcement["_id"]
    
    return announcements


@router.get("/all")
def get_all_announcements() -> List[Dict[str, Any]]:
    """Get all announcements (for admin management panel)"""
    announcements = list(announcements_collection.find().sort("created_at", -1))
    
    for announcement in announcements:
        announcement["id"] = str(announcement["_id"])
        del announcement["_id"]
    
    return announcements


@router.post("/")
def create_announcement(message: str, expiration_date: str, start_date: Optional[str] = None, created_by: Optional[str] = None) -> Dict[str, Any]:
    """Create a new announcement"""
    if not message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    
    if not expiration_date:
        raise HTTPException(status_code=400, detail="Expiration date is required")
    
    announcement = {
        "message": message,
        "start_date": start_date if start_date else None,
        "expiration_date": expiration_date,
        "created_by": created_by,
        "created_at": datetime.now().isoformat()
    }
    
    result = announcements_collection.insert_one(announcement)
    announcement["id"] = str(result.inserted_id)
    del announcement["_id"]
    
    return announcement


@router.put("/{announcement_id}")
def update_announcement(announcement_id: str, message: Optional[str] = None, expiration_date: Optional[str] = None, start_date: Optional[str] = None) -> Dict[str, Any]:
    """Update an announcement"""
    try:
        obj_id = ObjectId(announcement_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid announcement ID")
    
    announcement = announcements_collection.find_one({"_id": obj_id})
    if not announcement:
        raise HTTPException(status_code=404, detail="Announcement not found")
    
    update_data = {}
    if message is not None:
        if not message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        update_data["message"] = message
    
    if expiration_date is not None:
        update_data["expiration_date"] = expiration_date
    
    if start_date is not None:
        update_data["start_date"] = start_date
    
    if update_data:
        announcements_collection.update_one({"_id": obj_id}, {"$set": update_data})
        announcement.update(update_data)
    
    announcement["id"] = str(announcement["_id"])
    del announcement["_id"]
    
    return announcement


@router.delete("/{announcement_id}")
def delete_announcement(announcement_id: str) -> Dict[str, str]:
    """Delete an announcement"""
    try:
        obj_id = ObjectId(announcement_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid announcement ID")
    
    result = announcements_collection.delete_one({"_id": obj_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")
    
    return {"message": "Announcement deleted successfully"}
