'use strict'
/* The names that a reader sees for services, groups and types of resources. */
globalThis.Piarun ??= {}
{
    // Services whose name is more than their key with a capital letter.
    const SERVICES = Object.freeze({
        aad: 'Azure Active Directory', acm: 'ACM', actiontrail: 'ActionTrail', apigateway: 'API Gateway',
        appgateway: 'Application Gateway', appservice: 'App Services', awslambda: 'Lambda', cloudformation: 'CloudFormation',
        cloudfront: 'CloudFront', cloudmemorystore: 'Cloud Memorystore', cloudsql: 'Cloud SQL', cloudstorage: 'Cloud Storage',
        cloudtrail: 'CloudTrail', cloudwatch: 'CloudWatch', computeengine: 'Compute Engine', dns: 'DNS', docdb: 'DocumentDB',
        dynamodb: 'DynamoDB', ec2: 'EC2', ecr: 'ECR', ecs: 'ECS', efs: 'EFS', eks: 'EKS', elasticache: 'ElastiCache', elb: 'ELB',
        elbv2: 'ELBV2', emr: 'EMR', eventbridge: 'EventBridge', guardduty: 'GuardDuty', iam: 'IAM', keyvault: 'Key Vault',
        kms: 'KMS', kubernetesengine: 'GKE', loadbalancer: 'Load Balancer', loggingmonitoring: 'Azure Monitor', msk: 'MSK',
        objectstorage: 'Object Storage', opensearch: 'OpenSearch', oss: 'OSS', ram: 'RAM', rbac: 'RBAC', rds: 'RDS',
        rediscache: 'Redis Cache', redshift: 'RedShift', sagemaker: 'SageMaker', secretsmanager: 'Secrets Manager',
        securitycenter: 'Security Center', ses: 'SES', sns: 'SNS', sqldatabase: 'SQL Database', sqs: 'SQS', ssm: 'Systems Manager',
        stackdriverlogging: 'Stackdriver Logging', stackdrivermonitoring: 'Stackdriver Monitoring',
        stepfunctions: 'Step Functions', storageaccounts: 'Storage Accounts', virtualmachines: 'Virtual Machines', vpc: 'VPC',
    })

    const capitalised = text => text.charAt(0).toUpperCase() + text.slice(1)

    /** dns_domains: Dns Domains. Single letters belong together, v_p_c: VPC. */
    const words = name => name.split('_').map(capitalised).join(' ').replace(/\b(\w) (?=\w\b)/g, '$1')

    /** The entry of a summary. Its key is a text already, or a name like that of a resource type. */
    const summaryName = key => key.includes('_') ? words(key) : capitalised(key)

    const serviceName = key => Object.hasOwn(SERVICES, key) ? SERVICES[key] : words(key)

    Object.assign(Piarun, {capitalised, words, summaryName, serviceName})
}
