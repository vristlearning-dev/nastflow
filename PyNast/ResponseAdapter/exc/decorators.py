
import functools
from . import exc as app_exc
from . import exc_enum as enums

def handle_builder_errors(func):
    """
    Decorator to provide a robust safety net for builder methods.
    
    It lets our *known* V3 exceptions (ResponseAdapterError and its children)
    pass through untouched, but catches any other *unknown* fatal Python
    exceptions (AttributeError, TypeError, KeyError, etc.) and translates
    them into a standardized V3 exception.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            # 1. Run the original method (e.g., "with_view")
            return func(*args, **kwargs)

        # 2. Let our OWN known exceptions pass through!
        except app_exc.ResponseAdapterError as e:
            raise e

        # 3. CATCH THE UNKNOWN FATAL ERROR
        except Exception as e:
            # 4. TRANSLATE IT using our factory
            raise app_exc.SectionBuilderError.create(
                code=enums.SectionBuilderCode.GENERIC_BUILD_FAILURE,
                message=f"A fatal error occurred in {func.__name__}: {type(e).__name__}({e})",
                original_exception=e
            )
    return wrapper
