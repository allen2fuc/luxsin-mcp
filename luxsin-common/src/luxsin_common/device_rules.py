"""Device-side invariants shared by Agent proposals and direct MCP writes."""


def dependencies(fields, updates):
    """Requirements apply to writes, not saved configuration masked by Bypass."""
    for key, value in updates.items():
        rules = fields.get(key, {}).get('x-requires', {})
        for ref, expected in rules.get(str(value), rules.get('*', {})).items():
            yield key, ref, expected


def check_dependencies(fields, updates, state):
    merged = {**state, **updates}
    errors = []
    for key, ref, expected in dependencies(fields, updates):
        allowed = expected if isinstance(expected, list) else [expected]
        actual = merged.get(ref)
        if type(actual) is not int or actual not in allowed:
            errors.append(f'{key} requires {ref}={expected}')
    if errors:
        raise ValueError('; '.join(errors))


def processing_status(state):
    """Report the configured virtual room separately from its audible state."""
    enabled, dsp, audio = (state.get(k) for k in ('virtual_room_enable', 'dsp_enable', 'audio_enable'))
    if not all(type(v) is int and v in (0, 1) for v in (enabled, dsp, audio)):
        return 'unknown'
    if audio and (enabled or not dsp):
        return 'conflict'
    if not enabled:
        return 'disabled'
    return 'active' if dsp else 'bypassed'
