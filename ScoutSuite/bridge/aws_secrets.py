"""The detector for secrets in AWS settings, with the patterns that all providers of the program share."""
from piarun.providers.aws.resources.secret_detection import secret_detector
from ScoutSuite.providers.utils import secret_patterns

SECRET_DETECTOR = secret_detector(secret_patterns)
detect_in_text, detect_in_variables = SECRET_DETECTOR.find, SECRET_DETECTOR.find_in_variables
