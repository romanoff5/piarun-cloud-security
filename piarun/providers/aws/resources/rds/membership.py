"""Whether an RDS instance belongs to a cluster."""


def cluster_membership(raw_instance):
    # Aurora / Multi-AZ DB cluster deletion protection lives on DBCluster.
    # A malformed membership field must never imply a standalone instance.
    cluster_id = raw_instance.get('DBClusterIdentifier')
    named = isinstance(cluster_id, str) and bool(cluster_id.strip())
    return {'DBClusterIdentifier': cluster_id if named else None,
            'is_cluster_member': False if cluster_id is None else True if named else None}
