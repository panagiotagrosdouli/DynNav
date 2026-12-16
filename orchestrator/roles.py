"""Role configuration; branch names are reserved templates, not claimed refs."""
SCOPES = (
    ('Mathematics and Core Science','C00-C07 proofs, scientific code and numerical contracts'),
    ('Artificial Intelligence','C08-C27 learning, calibration and controlled baselines'),
    ('ROS 2 and Robotics','Nav2, ROS 2 interfaces and native integration'),
    ('Documentation and Audit','Bilingual documentation, provenance and repository audit'),
    ('Web and Deployment','Research Studio, web/API and deployment validation'),
    ('Authentic Data and Experiments','Source provenance, statistical designs and negative results'),
    ('QA and Security','Independent regressions and defensive security'),
    ('Publications and Novelty','Manuscript, citations and claim boundaries'),
    ('Hardware Engineering','CAD, electronics, firmware and preliminary safety analysis'),
    ('Performance','Reproducible profiling and correctness parity'),
    ('Simulation and Digital Twins','Gazebo, RViz2 and simulator evidence'),
    ('Master Coordinator','Task coordination, PR review and integration'),
)
COMMON = ('Work only on DynNav and the assigned package. Preserve negative results and exact evidence. '
          'Do not invent tests, credentials, measurements or activity. Do not deploy, buy services, '
          'actuate hardware, change safety gates, or merge without authorized independent gates. '
          'Report exact source, commands, actual results and blockers.')
ROLES = {f'{i:02}':dict(name=name,scope=scope,system_prompt=f'Agent {i:02}: {scope}. {COMMON}',
          branch_template=f'autonomous/agent-{i:02}/<task-id>',workspace_template='<state>/attempts/<lease-token>',
          acceptance=['Exact source and task scope','Actual relevant tests and evidence','Independent review before integration'],
          daily_micro_usd=0,monthly_micro_usd=0,model_enabled=False)
         for i,(name,scope) in enumerate(SCOPES,1)}
