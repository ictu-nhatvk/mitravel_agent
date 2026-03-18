from typing import List

from extensions.ext_database import db
from models.account import TenantPlan


class TenantPlanService:
    @staticmethod
    def list_plans(active_only: bool = True) -> List[TenantPlan]:
        """Return list of TenantPlan objects. If active_only is True, filter by is_active.

        :param active_only: whether to return only active plans
        :return: list of TenantPlan
        """
        query = db.session.query(TenantPlan)
        if active_only:
            query = query.filter(TenantPlan.is_active == True)
        return query.order_by(TenantPlan.price.asc(), TenantPlan.created_at.asc()).all()

    @staticmethod
    def update_plan(plan_id: str, data: dict) -> TenantPlan:
        """Update a tenant plan.
        
        :param plan_id: the plan id
        :param data: the data to update
        :return: the updated plan
        """
        plan = db.session.query(TenantPlan).filter(TenantPlan.id == plan_id).first()
        if not plan:
            raise ValueError(f"Plan {plan_id} not found")

        if 'name' in data:
            plan.name = data['name']
        if 'price' in data:
            plan.price = data['price']
        if 'is_active' in data:
            plan.is_active = data['is_active']
        if 'is_default' in data:
            if data['is_default']:
                # Ensure no other default plan
                db.session.query(TenantPlan).filter(TenantPlan.id != plan_id).update({"is_default": False})
            plan.is_default = data['is_default']
        if 'details' in data:
            plan.details = data['details']

        db.session.commit()
        return plan

    @staticmethod
    def create_plan(data: dict) -> TenantPlan:
        """Create a new tenant plan.
        
        :param data: the data to create
        :return: the created plan
        """
        if data.get('is_default'):
            # Ensure no other default plan
            db.session.query(TenantPlan).update({"is_default": False})
        
        plan = TenantPlan(
            name=data.get('name'),
            price=data.get('price', 0),
            is_active=data.get('is_active', True),
            is_default=data.get('is_default', False),
            details=data.get('details', {})
        )
        
        db.session.add(plan)
        db.session.commit()
        return plan

    @staticmethod
    def delete_plan(plan_id: str):
        """Delete a tenant plan.
        
        :param plan_id: the plan id
        """
        plan = db.session.query(TenantPlan).filter(TenantPlan.id == plan_id).first()
        if not plan:
            raise ValueError(f"Plan {plan_id} not found")
            
        db.session.delete(plan)
        db.session.commit()
