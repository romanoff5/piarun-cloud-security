"""Whether an alarm does anything."""


def monitoring_action_status(raw_alarm):
    actions = raw_alarm.get('AlarmActions')
    enabled = raw_alarm.get('ActionsEnabled')
    return (
        'not_applicable' if isinstance(actions, list) and not actions
        else 'disabled' if isinstance(actions, list) and actions and enabled is False
        else 'enabled' if isinstance(actions, list) and actions and enabled is True
        else 'unknown')
