"""
CRM Sync Service
Handles synchronization of user data to external CRM systems (Supabase)
"""

import json
import logging
import urllib.parse
from datetime import datetime
from typing import Optional

import httpx
from flask import current_app


class CRMSyncService:
    """Service for syncing contacts to Supabase CRM"""
    
    _cached_sales_id = None  # Cache sales_id to avoid repeated API calls

    @classmethod
    def _get_config(cls, key: str) -> str:
        """Get configuration value"""
        return current_app.config.get(key)

    @classmethod
    def get_sales_id(cls) -> Optional[int]:
        """
        Get the first active sales person ID from CRM
        
        Returns:
            int: Sales ID or None if not found
        """
        if cls._cached_sales_id is not None:
            return cls._cached_sales_id
        
        try:
            url = f"{cls._get_config('SALES_SUPABASE_URL')}/rest/v1/sales?offset=0&limit=1"
            headers = {
                "apikey": cls._get_config('SALES_SUPABASE_KEY'),
                "Authorization": f"Bearer {cls._get_config('SALES_SUPABASE_KEY')}",
            }
            
            response = httpx.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                sales_list = response.json()
                if sales_list:
                    cls._cached_sales_id = sales_list[0].get('id')
                    logging.info(f"Retrieved sales_id: {cls._cached_sales_id} from CRM")
                    return cls._cached_sales_id
                    
            logging.warning("No active sales found in CRM")
            return None
                
        except Exception as e:
            logging.error(f"Error fetching sales ID: {str(e)}")
            return None
    
    @classmethod
    def sync_contact_to_crm(
        cls,
        email: str,
        first_name: str,
        last_name: Optional[str] = None,
        phone_number: Optional[str] = None,
        gender: Optional[str] = None,
        sales_id: Optional[int] = None,
    ) -> bool:
        """
        Sync contact to Supabase CRM after user registration
        
        Args:
            email: User's email address
            first_name: User's first name
            last_name: User's last name (optional)
            phone_number: User's phone number (optional)
            gender: User's gender (optional, default: 'male')
            sales_id: Sales person ID (optional, will auto-fetch if not provided)
            
        Returns:
            bool: True if sync successful, False otherwise
        """
        try:
            # Get sales_id if not provided
            if sales_id is None:
                sales_id = cls.get_sales_id()
                if sales_id is None:
                    logging.error("Unable to get sales_id, using default value 1")
                    sales_id = 1  # Fallback to default
            
            # Prepare contact data
            now = datetime.utcnow().isoformat() + 'Z'
            
            # Split name if needed
            if not last_name and ' ' in first_name:
                first_name, last_name = first_name.rsplit(' ', 1)
            
            contact_data = {
                "sales_id": sales_id,
                "gender": gender or "male",
                "first_name": first_name,
                "last_name": last_name or "",
                "email_jsonb": [{"email": email, "type": "Work"}],
                "phone_jsonb": [{"phone": phone_number, "type": "Work"}] if phone_number else [],
                "has_newsletter": False,
                "first_seen": now,
                "last_seen": now,
                "tags": [],
            }

            # API request
            url = f"{cls._get_config('SALES_SUPABASE_URL')}/rest/v1/contacts"
            headers = {
                "apikey": cls._get_config('SALES_SUPABASE_KEY'),
                "Authorization": f"Bearer {cls._get_config('SALES_SUPABASE_KEY')}",
                "Content-Type": "application/json",
                "Prefer": "return=representation"
            }
            
            response = httpx.post(url, json=contact_data, headers=headers, timeout=10)
            
            if response.status_code in [200, 201]:
                logging.info(f"Successfully synced contact to CRM: {email}")
                return True
            
            logging.error(f"Failed to sync contact to CRM. Status: {response.status_code}, Response: {response.text}")
            return False
                
        except Exception as e:
            logging.error(f"Error syncing contact to CRM: {str(e)}")
            return False
        
    @classmethod
    def get_contact_by_email(cls, email: str) -> Optional[dict]:
        """
        Get contact details from Supabase CRM by email
        
        Args:
            email: Email address to search
        Returns:
            dict: Contact details if found, None otherwise
        """
        try:
            filter_json = json.dumps([{"email": email}])
            encoded = urllib.parse.quote(filter_json)
            url = f"{cls._get_config('SALES_SUPABASE_URL')}/rest/v1/contacts_summary?email_jsonb=cs.{encoded}"
            
            headers = {
                "apikey": cls._get_config('SALES_SUPABASE_KEY'),
                "Authorization": f"Bearer {cls._get_config('SALES_SUPABASE_KEY')}",
            }
            
            response = httpx.get(url, headers=headers, timeout=10)
            
            if response.status_code == 200:
                contacts = response.json()
                if contacts:
                    logging.info(f"Contact found in CRM for email: {email}")
                    return contacts[0]
                    
            logging.info(f"No contact found in CRM for email: {email}")
            return None
                
        except Exception as e:
            logging.error(f"Error fetching contact by email: {str(e)}")
            return None
        
    @classmethod
    def update_phone_number(cls, email: str, phone_number: str) -> bool:
        """
        Update phone number for an existing contact in Supabase CRM
        
        Args:
            email: Email of the contact to update
            phone_number: New phone number to set
            
        Returns:
            bool: True if update successful, False otherwise
        """
        try:
            contact = cls.get_contact_by_email(email)
            if not contact:
                logging.error(f"Contact with email {email} not found in CRM")
                return False

            url = f"{cls._get_config('SALES_SUPABASE_URL')}/rest/v1/contacts?id=eq.{contact['id']}"
            headers = {
                "apikey": cls._get_config('SALES_SUPABASE_KEY'),
                "Authorization": f"Bearer {cls._get_config('SALES_SUPABASE_KEY')}",
                "Content-Type": "application/json",
                "Prefer": "return=representation"
            }
            
            update_data = {
                "phone_jsonb": [{"number": phone_number, "type": "Work"}]
            }
            
            response = httpx.patch(url, json=update_data, headers=headers, timeout=10)
            
            if response.status_code == 200:
                logging.info(f"Successfully updated phone number for contact ID: {contact['id']}")
                return True
                
            logging.error(f"Failed to update phone number. Status: {response.status_code}, Response: {response.text}")
            return False
                
        except Exception as e:
            logging.error(f"Error updating phone number: {str(e)}")
            return False