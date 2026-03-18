from typing import List, Optional
from extensions.ext_database import db
from models.account import Tenant, TenantIndustryJoin
from models.industry import Industry


class IndustryService:
    
    @staticmethod
    def get_all_industries() -> List[Industry]:
        """Lấy tất cả industries"""
        return Industry.query.all()
    
    @staticmethod
    def get_industry_by_id(industry_id: str) -> Optional[Industry]:
        """Lấy industry theo ID"""
        return Industry.query.filter_by(id=industry_id).first()
    
    @staticmethod
    def get_tenant_industries(tenant_id: str) -> List[TenantIndustryJoin]:
        """Lấy danh sách industries của một tenant"""
        tenant_industries = TenantIndustryJoin.query.filter_by(tenant_id=tenant_id).all()
        
        # Manually load industry data for each join record since we don't have relationships
        for tij in tenant_industries:
            tij.industry = Industry.query.filter_by(id=tij.industry_id).first()
        
        return tenant_industries
    
    @staticmethod
    def update_tenant_industries(
        tenant_id: str, 
        industry_ids: List[str]
    ) -> Tenant:
        """
        Cập nhật industries cho tenant
        - Xóa các industries cũ không có trong danh sách mới
        - Thêm các industries mới
        """
        tenant = Tenant.query.filter_by(id=tenant_id).first()
        if not tenant:
            raise ValueError(f"Tenant {tenant_id} not found")
        
        # Lấy danh sách hiện tại
        current_tenant_industries = TenantIndustryJoin.query.filter_by(tenant_id=tenant_id).all()
        current_industry_ids = {toi.industry_id for toi in current_tenant_industries}
        new_industry_ids = set(industry_ids)
        
        # Xóa các industries không còn trong danh sách mới
        to_remove = current_industry_ids - new_industry_ids
        for industry_id in to_remove:
            TenantIndustryJoin.query.filter_by(
                tenant_id=tenant_id, 
                industry_id=industry_id
            ).delete()
        
        # Thêm các industries mới
        to_add = new_industry_ids - current_industry_ids
        for industry_id in to_add:
            # Kiểm tra industry có tồn tại không
            industry = Industry.query.filter_by(id=industry_id).first()
            if not industry:
                continue  # Bỏ qua nếu industry không tồn tại
            
            tenant_industry = TenantIndustryJoin(
                tenant_id=tenant_id,
                industry_id=industry_id
            )
            db.session.add(tenant_industry)
        
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            raise e
        return tenant
    
    @staticmethod
    def create_industry(name: str) -> Industry:
        """Tạo industry mới"""
        # Assuming 'name' is a string for the default language, e.g., English
        industry = Industry(name_i18n={"en": name})
        db.session.add(industry)
        db.session.commit()
        return industry

