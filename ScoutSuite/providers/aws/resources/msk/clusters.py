from ScoutSuite.providers.aws.resources.base import AWSResources
from ScoutSuite.providers.aws.resources.public_policy import load_policy
from ScoutSuite.providers.aws.resources.secretsmanager.secrets import analyze_policy


def _enabled(options, *path):
    for name in path:
        options = (options or {}).get(name)
    return (options or {}).get('Enabled') is True


def authentication_methods(settings):
    """Methods by which a client can identify itself. An empty list means that none is turned on."""
    methods = {'iam': _enabled(settings, 'Sasl', 'Iam'), 'scram': _enabled(settings, 'Sasl', 'Scram'),
               'mutual_tls': _enabled(settings, 'Tls') or bool(
                   ((settings or {}).get('Tls') or {}).get('CertificateAuthorityArnList'))}
    return [name for name, on in methods.items() if on]


class Clusters(AWSResources):
    def __init__(self, facade, region):
        super().__init__(facade)
        self.region = region

    async def fetch_all(self):
        for raw in await self.facade.msk.get_clusters(self.region):
            self[raw['ClusterName']] = self._parse_cluster(raw)

    def _parse_cluster(self, raw):
        policy, policy_status = ({}, 'unknown') if raw['_policy'] is None else load_policy(raw['_policy'].get('Policy'))
        exposure, principals = analyze_policy(policy, policy_status, self.facade.owner_id)
        cluster = {
            'id': raw['ClusterName'], 'name': raw['ClusterName'], 'arn': raw['ClusterArn'], 'region': self.region,
            'type': raw.get('ClusterType'), 'state': raw.get('State'), 'created': str(raw.get('CreationTime') or ''),
            'tags': raw.get('Tags') or {}, 'policy': policy, 'policy_status': policy_status,
            'policy_exposure': exposure, 'policy_external_principals': principals,
        }
        cluster.update(self._parse_provisioned(raw.get('Provisioned')) if raw.get('ClusterType') == 'PROVISIONED'
                       else self._parse_serverless(raw.get('Serverless') or {}))
        return cluster

    @staticmethod
    def _parse_provisioned(raw):
        settings = raw or {}
        nodes, encryption = settings.get('BrokerNodeGroupInfo') or {}, settings.get('EncryptionInfo') or {}
        public = ((nodes.get('ConnectivityInfo') or {}).get('PublicAccess') or {}).get('Type')
        transit = encryption.get('EncryptionInTransit') or {}
        authentication = settings.get('ClientAuthentication')
        methods, logs = authentication_methods(authentication), (settings.get('LoggingInfo') or {}).get('BrokerLogs') or {}
        destinations = {name: {'log_group': row.get('LogGroup'), 'bucket': row.get('Bucket'),
                               'delivery_stream': row.get('DeliveryStream')}
                        for name, row in logs.items() if row.get('Enabled') is True}
        return {
            'kafka_version': (settings.get('CurrentBrokerSoftwareInfo') or {}).get('KafkaVersion'),
            'broker_count': settings.get('NumberOfBrokerNodes'), 'instance_type': nodes.get('InstanceType'),
            'subnet_ids': nodes.get('ClientSubnets') or [], 'security_group_ids': nodes.get('SecurityGroups') or [],
            'public_access_type': public,
            'public_access': 'unknown' if not public else 'disabled' if public == 'DISABLED' else 'enabled',
            'authentication_methods': methods,
            # Without any method, a cluster accepts clients that do not identify themselves.
            'unauthenticated_access': 'unknown' if raw is None else
            'allowed' if _enabled(authentication, 'Unauthenticated') or not methods else 'denied',
            'client_encryption': transit.get('ClientBroker'),
            'client_plaintext': {'TLS': 'denied', 'TLS_PLAINTEXT': 'allowed', 'PLAINTEXT': 'allowed'}.get(
                transit.get('ClientBroker'), 'unknown'),
            'broker_encryption': {True: 'enabled', False: 'disabled'}.get(transit.get('InCluster'), 'unknown'),
            'kms_key_id': (encryption.get('EncryptionAtRest') or {}).get('DataVolumeKMSKeyId'),
            'broker_log_destinations': destinations,
            'broker_logs': 'unknown' if raw is None else 'enabled' if destinations else 'disabled',
        }

    @staticmethod
    def _parse_serverless(raw):
        """A serverless cluster is private, encrypted and always asks for IAM; it has no such settings."""
        networks = raw.get('VpcConfigs') or []
        return {
            'subnet_ids': [value for row in networks for value in row.get('SubnetIds') or []],
            'security_group_ids': [value for row in networks for value in row.get('SecurityGroupIds') or []],
            'authentication_methods': authentication_methods(raw.get('ClientAuthentication')),
        }
