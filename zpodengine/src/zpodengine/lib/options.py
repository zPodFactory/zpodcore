def task_namer(name):
    return {"name": name, "task_run_name": name}


def task_options_setup(*, prefix="", **default_kwargs):
    """Task options for a flow's tasks: the name, and the hooks that write one
    activity-log step per task of a zPod flow."""
    from zpodengine.lib.event_hooks import step_hook

    hooks = {"on_completion": [step_hook], "on_failure": [step_hook]}

    def inner(*, name, **kwargs):
        return hooks | default_kwargs | task_namer(f"{prefix}: {name}") | kwargs

    return inner
