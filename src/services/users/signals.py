from django.db.models.signals import post_save
from django.dispatch import receiver

from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
# from src.services.management.models import Zone, SubZone, EconomicActivity, District, Designation
# from src.services.users.models import User
# from src.services.appeals.models import Appeal
# from src.services.workers.models import Worker,Dependent,WorkerTransfer
# from src.services.benefits.models import MedicalUnit,MedicalBenefits,MedicalReimbursement,CashBenefits,BenefitType
# from src.services.factories.models import (Factory,FactoryBranch,FactoryMember,FactoryDocument,FactoryBranchMember,
#                                            Inspector, Contractor, FactoryContractor, FactoryContribution, FactoryInspection)

# MODEL_CLASS_LOOKUP = {
#     'management': {
#         'zone': Zone, 'subzone': SubZone, 'district': District, 'economicactivity': EconomicActivity, 'designation': Designation
#     },
#     'users': {
#         'user': User
#     },
#     'factories': {
#         'factory': Factory, 'contractor': Contractor, 'factorycontractor': FactoryContractor,
#         'factorycontribution': FactoryContribution, 'factoryinspection': FactoryInspection,
#         'factorybranch': FactoryBranch, 'factorymember': FactoryMember, 'factorydocument': FactoryDocument,
#         'inspector': Inspector,'factorybranchmember':FactoryBranchMember
#     },
#     'appeals': {
#         'appeal': Appeal
#     },
#     'benefits': {
#         'medicalunit': MedicalUnit, 'medicalbenefits': MedicalBenefits,
#         'medicalreimbursement': MedicalReimbursement, 'cashbenefits': CashBenefits,
#         'benefittype': BenefitType
#     },
#     'workers': {
#         'worker': Worker, 'dependent': Dependent,'workertransfer':WorkerTransfer
#     },
# }

_all_model_keys = set()
# for models_dict in MODEL_CLASS_LOOKUP.values():
#     _all_model_keys.update(models_dict.keys())

ROLE_MODEL_PERMISSIONS = {
    "commissioner": {
        # management related permissions - Full access for monitoring
        "zone": ["view", "add", "change", "delete"],
        "subzone": ["view", "add", "change", "delete"],
        "district": ["view", "add", "change", "delete"],
        "economicactivity": ["add", "change", "view", "delete"],
        "designation": ["add", "change", "view", "delete"],

        # worker related permissions - Full access for monitoring
        "worker": ["add", "change", "view", "delete"],
        "dependent": ["add", "change", "view", "delete"],
        "workertransfer": ["add", "change", "view", "delete"],

        # factory related permissions - Full access for monitoring and approval
        "factory": ["add", "change", "view", "delete"],
        "factorybranch": ["add", "change", "view", "delete"],
        "factorymember": ["add", "change", "view", "delete"],
        "factorybranchmember": ["add", "change", "view", "delete"],
        "factorycontractor": ["add", "change", "view", "delete"],
        "factorycontribution": ["add", "change", "view", "delete"],
        "factoryinspection": ["add", "change", "view", "delete"],
        "factorydocument": ["add", "change", "view", "delete"],
        "appeal": ["view"],

        # inspector and contractor related permissions
        "inspector": ["add", "change", "view", "delete"],
        "contractor": ["add", "change", "view", "delete"],

        # benefits related permissions - Full monitoring access
        "medicalunit": ["add", "change", "view", "delete"],
        "medicalbenefits": ["add", "change", "view", "delete"],
        "medicalreimbursement": ["add", "change", "view", "delete"],
        "cashbenefits": ["add", "change", "view", "delete"],
        "benefittype": ["add", "change", "view", "delete"],

        # user management - Can delegate powers
        "user": ["add", "change", "delete", "view"],
    },
    "vice_commissioner": {
        # management related permissions - Same as commissioner when absent
        "zone": ["view", "add", "change", "delete"],
        "subzone": ["view", "add", "change", "delete"],
        "district": ["view", "add", "change", "delete"],
        "economicactivity": ["add", "change", "view", "delete"],
        "designation": ["add", "change", "view", "delete"],

        # worker related permissions
        "worker": ["add", "change", "view", "delete"],
        "dependent": ["add", "change", "view", "delete"],
        "workertransfer": ["add", "change", "view", "delete"],

        # factory related permissions - Can forward notifications
        "factory": ["add", "change", "view", "delete"],
        "factorybranch": ["add", "change", "view", "delete"],
        "factorymember": ["add", "change", "view", "delete"],
        "factorybranchmember": ["add", "change", "view", "delete"],
        "factorycontractor": ["add", "change", "view", "delete"],
        "factorycontribution": ["add", "change", "view", "delete"],
        "factoryinspection": ["add", "change", "view", "delete"],
        "factorydocument": ["add", "change", "view", "delete"],
        "appeal": ["view"],

        # inspector and contractor related permissions
        "inspector": ["add", "change", "view", "delete"],
        "contractor": ["add", "change", "view", "delete"],

        # benefits related permissions
        "medicalunit": ["add", "change", "view", "delete"],
        "medicalbenefits": ["add", "change", "view", "delete"],
        "medicalreimbursement": ["add", "change", "view", "delete"],
        "cashbenefits": ["add", "change", "view", "delete"],
        "benefittype": ["add", "change", "view", "delete"],

        "user": ["add", "change", "delete", "view"],
    },
    "directorcontribution": {
        # management related permissions - View only for monitoring
        "zone": ["view"],
        "subzone": ["view"],
        "district": ["view"],
        "economicactivity": ["view"],
        "designation": ["view"],

        # worker related permissions - Can monitor registration
        "worker": ["add", "change", "view"],
        "dependent": ["add", "change", "view"],
        "workertransfer": ["add", "change", "view"],

        # factory related permissions - View factories, add contributions
        "factory": ["view"],
        "factorybranch": ["view"],
        "factorymember": ["view"],
        "factorybranchmember": ["view"],
        "factorycontractor": ["view"],
        "factorycontribution": ["add", "change", "view"],  # Key permission - add contribution
        "factoryinspection": ["view"],
        "factorydocument": ["view"],
        "appeal": ["view"],

        # inspector and contractor related permissions
        "inspector": ["view"],
        "contractor": ["view"],

        # benefits related permissions - View for monitoring
        "medicalunit": ["view"],
        "medicalbenefits": ["view"],
        "medicalreimbursement": ["view"],
        "cashbenefits": ["view"],
        "benefittype": ["view"],

        # Communication and monitoring role
        "user": ["view"],  # Can view other users
    },
    "deputy_directorcontribution": {
        # management related permissions - Can modify for coordination
        "zone": ["view", "change"],
        "subzone": ["view", "change"],
        "district": ["view", "change"],
        "economicactivity": ["view", "change"],
        "designation": ["view", "change"],

        # worker related permissions
        "worker": ["add", "change", "view"],
        "dependent": ["add", "change", "view"],
        "workertransfer": ["add", "change", "view"],

        # factory related permissions - Linked with zonal directors
        "factory": ["view", "change"],
        "factorybranch": ["add", "change", "view"],
        "factorymember": ["add", "change", "view"],
        "factorybranchmember": ["add", "change", "view"],
        "factorycontractor": ["add", "change", "view"],
        "factorycontribution": ["add", "change", "view"],
        "factoryinspection": ["add", "change", "view"],
        "factorydocument": ["add", "change", "view"],
        "appeal": ["add", "change", "view"],

        # inspector and contractor related permissions
        "inspector": ["add", "change", "view"],
        "contractor": ["add", "change", "view"],

        # benefits related permissions
        "medicalunit": ["view"],
        "medicalbenefits": ["view"],
        "medicalreimbursement": ["view"],
        "cashbenefits": ["view"],
        "benefittype": ["view"],

        # Can view AD & DD area users
        "user": ["view"],
    },
    "deputy_directorareas": {

        "factory": ["add", "change", "view"],
        "factorybranch": ["add", "change", "view"],
        "factorymember": ["add", "change", "view"],
        "factorybranchmember": ["add", "change", "view"],
        "factorycontractor": ["add", "change", "view"],
        "factorycontribution": ["add", "change", "view"],  # Collection responsibility
        "factoryinspection": ["add", "change", "view"],
        "factorydocument": ["add", "change", "view"],
        "appeal": ["add", "change", "view"],  # Worker registration applications

        # worker related permissions - For worker registration under Section 22
        "worker": ["add", "change", "view"],
        "dependent": ["add", "change", "view"],
        "workertransfer": ["add", "change", "view"],

        # benefits related permissions - Cash benefits distribution
        "medicalunit": ["view"],
        "medicalbenefits": ["view"],
        "medicalreimbursement": ["view"],
        "cashbenefits": ["add", "change", "view"],  # Key permission - distribution
        "benefittype": ["view"],

        # Can assign credentials to factories
        "user": ["add", "change", "view"],
    },
    "assistant_director": {
        # factory related permissions - Field operations
        "factory": ["add", "change", "view"],
        "factorybranch": ["add", "change", "view"],
        "factorymember": ["add", "change", "view"],
        "factorybranchmember": ["add", "change", "view"],
        "factorycontractor": ["add", "change", "view"],
        "factorycontribution": ["add", "change", "view"],  # Ensure timely contribution
        "factoryinspection": ["add", "change", "view"],
        "factorydocument": ["add", "change", "view"],
        "appeal": ["add", "change", "view"],

        # worker related permissions - R1, R2 form registration
        "worker": ["add", "change", "view"],
        "dependent": ["add", "change", "view"],
        "workertransfer": ["add", "change", "view"],

        # benefits related permissions
        "medicalunit": ["view"],
        "medicalbenefits": ["view"],
        "medicalreimbursement": ["view"],
        "cashbenefits": ["view"],
        "benefittype": ["view"],

        # Can assign credentials to approved factories
        "user": ["add", "change", "view"],
    },
    "co_registrar": {
        # worker related permissions - Primary focus on worker registration
        "worker": ["add", "change", "view"],
        "dependent": ["add", "change", "view"],
        "workertransfer": ["add", "change", "view"],

        # medical unit related permissions
        "medicalunit": ["view"],

        # factory related permissions - Limited view for context
        "factory": ["view"],
        "factorybranch": ["view"],
        "factorymember": ["view"],
        "factorybranchmember": ["view"],
        "factorycontractor": ["view"],
        "factorycontribution": ["view"],
        "factoryinspection": ["view"],
        "factorydocument": ["view"],
        "appeal": ["view"],

        # RFID card printing operations
        "benefittype": ["view"],  # For E-card context
    },
    "co_contributor": {
        # worker related permissions - For contribution context
        "worker": ["view"],
        "dependent": ["view"],
        "workertransfer": ["view"],

        # factory related permissions - Contribution management focus
        "factory": ["view", "change"],
        "factorybranch": ["view"],
        "factorymember": ["view"],
        "factorybranchmember": ["view"],
        "factorycontractor": ["view"],
        "factorycontribution": ["add", "change", "view"],  # Primary responsibility
        "factoryinspection": ["view"],
        "factorydocument": ["view"],
        "appeal": ["view"],

        # Report generation permissions
        "economicactivity": ["view"],
        "zone": ["view"],
        "district": ["view"],

        # User management for factory credentials
        "user": ["add", "change", "view"],
    },
    "owner": {
        # factory related permissions - Self-management only
        "factory": ["view"],
        "factorybranch": ["view"],  # Their branches
        "factorymember": ["add", "view"],
        "factorybranchmember": ["view"],
        "factorycontractor": ["view"],
        "factorycontribution": ["view"],  # View their contributions
        "factorydocument": ["add", "change", "view", "delete"],  # Their documents
        "appeal": ["add", "change", "view",],

        # worker related permissions - Their workers only
        "worker": ["add", "change", "view"],  # Their workers
        "dependent": ["add", "change", "view"],  # Their workers' dependents
    },
    "branch_owner": {
        # factory related permissions - Branch-level only
        "factorybranch": ["view"],  # Their branch only
        "factorybranchmember": ["add", "change", "view"],  # Branch members
        "factorycontractor": ["view"],
        "factorycontribution": ["view"],
        "factorydocument": ["add", "change", "view", "delete"],  # Branch documents
        "appeal": ["add", "change", "view", "delete"],  # Branch appeals

        # worker related permissions - Branch workers only
        "worker": ["add", "change", "view"],  # Branch workers
        "dependent": ["add", "change", "view"],  # Branch workers' dependents
    },
    "labor": {
        # worker related permissions - Self-view only
        "worker": ["view"],  # Only their own record
        "dependent": ["view"],  # Only their own dependents

        # benefits related permissions - Self-view only
        "cashbenefits": ["view"],  # Their cash benefits
        "medicalbenefits": ["view"],  # Their medical benefits

        # complaint submission
        "appeal": ["add", "view"],  # Can submit and view their complaints
    },
}

# @receiver(post_save, sender=User)
# def assign_role_permissions(sender, instance, created, **kwargs):
#     if not created:
#         return
#
#     role = instance.role
#     if role not in ROLE_MODEL_PERMISSIONS:
#         return
#
#     role_perms = ROLE_MODEL_PERMISSIONS[role]
#     permissions_to_add = []
#
#     for model_name, perms in role_perms.items():
#         model_class = None
#         for models_dict in MODEL_CLASS_LOOKUP.values():
#             if model_name in models_dict:
#                 model_class = models_dict[model_name]
#                 break
#
#         if not model_class:
#             continue
#
#         try:
#             content_type = ContentType.objects.get_for_model(model_class)
#
#             codenames = [f"{perm_code}_{model_class._meta.model_name}" for perm_code in perms]
#             permissions = Permission.objects.filter(codename__in=codenames)
#             permissions_to_add.extend(permissions)
#
#             for codename in codenames:
#                 if not permissions.filter(codename=codename).exists():
#                     print(f"[WARNING] Permission '{codename}' does not exist for model '{model_name}'")
#         except ContentType.DoesNotExist:
#             print(f"[ERROR] ContentType for model '{model_name}' does not exist.")
#             continue
#
#     if permissions_to_add:
#         instance.user_permissions.add(*permissions_to_add)
#         print(f"[DEBUG] Assigned {len(permissions_to_add)} permissions to user '{instance.username}'")
#     else:
#         print(f"[DEBUG] No permissions assigned to user '{instance.username}'")
