from db import engine, Base
from sync_models import User, TeamMember, Manager, PTORequest
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_tables():
    """Create all database tables"""
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully!")

def seed_managers():
    """Add default managers for testing"""
    from sqlalchemy.orm import Session
    from passlib.context import CryptContext
    
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    with Session(engine) as session:
        # Check if managers already exist
        if session.query(Manager).count() > 0:
            print("Managers already exist, skipping seed data")
            return
        
        # Create default managers
        managers_data = [
            {
                "name": "Admin Manager",
                "email": "admin.manager@mswcvi.com",
                "role": "admin",
                "password": "admin123"
            },
            {
                "name": "Clinical Manager", 
                "email": "clinical.manager@mswcvi.com",
                "role": "clinical",
                "password": "clinical123"
            },
            {
                "name": "Super Admin",
                "email": "superadmin@mswcvi.com", 
                "role": "superadmin",
                "password": "super123"
            },
            {
                "name": "MOA Supervisor",
                "email": "moa.supervisor@mswcvi.com",
                "role": "moa_supervisor", 
                "password": "moa123"
            },
            {
                "name": "Echo Supervisor",
                "email": "echo.supervisor@mswcvi.com",
                "role": "echo_supervisor",
                "password": "echo123"
            }
        ]
        
        for manager_data in managers_data:
            # Create user record
            user = User(
                name=manager_data["name"],
                email=manager_data["email"],
                pto_balance_hours=60.0
            )
            session.add(user)
            session.flush()  # Get the user ID
            
            # Create manager record
            manager = Manager(
                user_id=user.id,
                role=manager_data["role"],
                password_hash=pwd_context.hash(manager_data["password"])
            )
            session.add(manager)
        
        session.commit()
        print(f"Created {len(managers_data)} default managers")

if __name__ == "__main__":
    create_tables()
    seed_managers()