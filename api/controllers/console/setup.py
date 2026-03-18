from functools import wraps

from flask import current_app, request
from flask_restful import Resource, reqparse

from extensions.ext_database import db
from libs.helper import email, str_len
from libs.password import valid_password
from libs.phone_number import valid_phone_number
from models.model import DifySetup
from services.account_service import AccountService, RegisterService, TenantService
from controllers.console.wraps import recaptcha_required
from . import api
from .error import AlreadySetupError, NotInitValidateError, NotSetupError
from .init_validate import get_init_validate_status
from .wraps import only_edition_self_hosted


class SetupApi(Resource):

    def get(self):
        return {'step': 'not_started'}

    @recaptcha_required
    @only_edition_self_hosted
    def post(self):
        # is set up
#         if get_setup_status():
#             raise AlreadySetupError()
#
#         # is tenant created
#         tenant_count = TenantService.get_tenant_count()
#         if tenant_count > 0:
#             raise AlreadySetupError()
    
        if not get_init_validate_status():
            raise NotInitValidateError()

        parser = reqparse.RequestParser()
        parser.add_argument('email', type=email,
                            required=True, location='json')
        parser.add_argument('name', type=str_len(
            30), required=True, location='json')
        parser.add_argument('password', type=valid_password,
                            required=True, location='json')
        parser.add_argument('phone_number', type=valid_phone_number, 
                            required=True, location ='json')
        # parser.add_argument('phone_number', type=str, required=False, location ='json')
        args = parser.parse_args()
        referer = request.headers.get('Referer')
        # if not args['phone_number']: 
        #     pn = '0'
        # else:
        #     pn = args['phone_number']

        # Register
        account = RegisterService.register(
            email=args['email'],
            name=args['name'],
            password=args['password'],
            phone_number=args['phone_number'],
            referer=referer
        )

        TenantService.create_owner_tenant_if_not_exist(account)

#         setup()
        AccountService.update_last_login(account, request)

        return {'result': 'success'}, 201


def setup():
    dify_setup = DifySetup(
        version=current_app.config['CURRENT_VERSION']
    )
    db.session.add(dify_setup)


def setup_required(view):
    @wraps(view)
    def decorated(*args, **kwargs):
        # check setup
        if not get_init_validate_status():
            raise NotInitValidateError()
        
        elif not get_setup_status():
            raise NotSetupError()

        return view(*args, **kwargs)

    return decorated


def get_setup_status():
    return True
#     if current_app.config['EDITION'] == 'SELF_HOSTED':
#         return DifySetup.query.first()
#     else:
#         return True

api.add_resource(SetupApi, '/setup')
