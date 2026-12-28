"""What a configuration recorder records, and whether it runs."""


def recorder_fields(raw_recorder):
    recorder = {}
    recorder['role_ARN'] = raw_recorder.get('roleARN')
    recorder['recording_group'] = raw_recorder.get('recordingGroup')
    status = raw_recorder.get('ConfigurationRecordersStatus') or {}
    recorder['enabled'] = status.get('recording')
    recorder['last_status'] = status.get('lastStatus')
    recorder['last_start_time'] = status.get('lastStartTime')
    recorder['last_status_change_time'] = status.get('lastStatusChangeTime')
    recorder['arn'] = raw_recorder.get('arn')
    recorder['recording_scope'] = raw_recorder.get('recordingScope')
    recorder['recording_mode'] = raw_recorder.get('recordingMode')
    recorder['recording_strategy'] = (
        (raw_recorder.get('recordingGroup') or {}).get('recordingStrategy')
    )
    recorder['service_principal'] = raw_recorder.get('servicePrincipal')
    recorder['status_complete'] = bool(status)
    return recorder
