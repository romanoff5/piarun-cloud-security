"""X-08: a secret in a start script is found whatever its variable is called, and a reference to a secret is not one.

https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/user-data.html advises against secrets in user data.
"""
import json

import pytest

from ScoutSuite.providers.aws.resources.secret_detection import detect_in_text


VALUE = 'synthetic-Pa55'


@pytest.mark.parametrize('line', [
    f'export DB_PASSWORD={VALUE}', f'password={VALUE}', f'MYSQL_ROOT_PASSWORD="{VALUE}"', f"app.db.password: '{VALUE}'",
    f'db-password: {VALUE}', f'GITHUB_TOKEN={VALUE}', f'{{"masterUserPassword": "{VALUE}"}}', f'STRIPE_API_KEY={VALUE}',
    f'OAUTH_CLIENT_SECRET={VALUE}', f'--db-password={VALUE}', f'_PASSWORD={VALUE}', 'DB_PASSWORD=changeme'])
def test_a_secret_is_found_and_never_shown(line):
    found = detect_in_text(f'#!/bin/bash\n{line}\n')
    assert {row['location'] for row in found} == {'line 2'}
    assert VALUE not in json.dumps(found) and 'changeme' not in json.dumps(found)


@pytest.mark.parametrize('line', [
    'DB_SECRET=arn:aws:secretsmanager:us-east-1:111111111111:secret:db', 'DB_PASSWORD="{{resolve:ssm:db}}"',
    'DB_PASSWORD=$(aws secretsmanager get-secret-value --secret-id db)', 'DB_PASSWORD=${PASSWORD}', 'USE_TOKEN=true',
    'DB_PASSWORD_FILE=/run/db', 'OLDPWD=/root/work', 'tokenizer=standard', 'PASSWORDS_ALLOWED=never', 'DB_PASSWORD=',
    'curl -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/'])
def test_references_switches_and_other_names_are_no_secrets(line):
    assert detect_in_text(line) == []
