# flake8: noqa

if __import__("typing").TYPE_CHECKING:
    # import apis into api package
    from pledge_api.api.authentication_api import AuthenticationApi
    from pledge_api.api.pledges_api import PledgesApi
    from pledge_api.api.system_api import SystemApi
    from pledge_api.api.users_api import UsersApi
    from pledge_api.api.whoop_data_api import WhoopDataApi
    
else:
    from lazy_imports import LazyModule, as_package, load

    load(
        LazyModule(
            *as_package(__file__),
            """# import apis into api package
from pledge_api.api.authentication_api import AuthenticationApi
from pledge_api.api.pledges_api import PledgesApi
from pledge_api.api.system_api import SystemApi
from pledge_api.api.users_api import UsersApi
from pledge_api.api.whoop_data_api import WhoopDataApi

""",
            name=__name__,
            doc=__doc__,
        )
    )
