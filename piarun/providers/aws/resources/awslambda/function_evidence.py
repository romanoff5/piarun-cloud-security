"""What the report says about the runtime of a function and about its environment variables, never their values."""
from piarun.model.lambda_runtimes import classify_lambda_runtime
from piarun.providers.run_context import get_current_run_context

LIFECYCLE = {'secure': 'supported', 'insecure': 'deprecated', 'not_applicable': 'image', 'unknown': 'unknown'}


def runtime_lifecycle_status(function):
    """supported, deprecated, image or unknown. function: with `runtime` and `package_type`."""
    return LIFECYCLE[classify_lambda_runtime(function)]


def add_environment(function_dict, environment, detector):
    """RC9: keep variable names, secret references and masked detections, never literal values.

    ListFunctions returns the Environment block; an Error there (e.g. a KMS key
    the scanner cannot use) leaves the evidence UNKNOWN.
    """
    function_dict['secret_detector_version'] = detector.version
    variables = environment.get('Variables') if isinstance(environment, dict) else None
    error = environment.get('Error') if isinstance(environment, dict) else None
    if error or (environment is not None and not isinstance(environment, dict)) or \
            (variables is not None and not isinstance(variables, dict)):
        context = get_current_run_context()
        if context is not None:
            context.record_collection_issue('partial', 'lambda', 'EnvironmentVariablesUnreadable')
        function_dict['env_variables_status'] = 'unknown'
        function_dict['env_variables_error_code'] = error.get('ErrorCode') if isinstance(error, dict) else None
        function_dict['env_variable_names'] = []
        function_dict['env_variables'] = {}
        function_dict['env_secret_detections'] = []
        function_dict['env_secret_status'] = 'unknown'
        return
    variables = variables or {}
    function_dict['env_variables_status'] = 'complete'
    function_dict['env_variable_names'] = list(variables.keys())
    function_dict['env_variables'] = {name: detector.summary(value) for name, value in variables.items()}
    function_dict['env_secret_detections'] = detector.find_in_variables(variables.items())
    function_dict['env_secret_status'] = ('detected' if function_dict['env_secret_detections'] else
                                          'none' if variables else 'no_variables')
