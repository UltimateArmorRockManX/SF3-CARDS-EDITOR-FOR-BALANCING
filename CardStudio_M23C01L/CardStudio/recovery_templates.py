"""Native Recover parameters, reused through the existing utility backend."""
RECOVERY_AMOUNTS={126:10,127:30,128:50,129:80,130:120,131:150,132:200,133:300}
COMPONENT='utility.restore_health.native_templates'


def operation(template_id,amount=None):
    if type(template_id) is not int or template_id not in RECOVERY_AMOUNTS:raise ValueError('Recover template must be126..133')
    value=RECOVERY_AMOUNTS[template_id] if amount is None else amount
    if type(value) is not int or not 0<=value<=32767:raise ValueError('Recovery amount must be0..32767HP')
    return dict(op='restore_health',amount=value)
