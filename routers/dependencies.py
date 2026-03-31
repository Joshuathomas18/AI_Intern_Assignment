import time
from fastapi import HTTPException
from uuid import UUID

# In-memory store for rate limiting: {project_id_string: last_request_timestamp}
project_rate_limits = {}

def check_rate_limit(project_id: UUID):
    """
    Enforces a 3-second cooldown per project to protect API credits.
    """
    current_time = time.time()
    last_request_time = project_rate_limits.get(str(project_id), 0)
    
    # Enforce a 3-second cooldown per project
    if current_time - last_request_time < 3: 
        raise HTTPException(
            status_code=429, 
            detail="Too many requests for this project. Please wait a few seconds."
        )
        
    # Update the timestamp
    project_rate_limits[str(project_id)] = current_time
