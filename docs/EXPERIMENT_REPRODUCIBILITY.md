# Experiment Reproducibility — PROJECT Ω

Every experiment run persisted in `experiment_runs` records:
- `owner_id`, optional `project_id`, and `lab` (`learning`, `world`, `science`, `safety`, `cognition`)
- `config` (algorithm, hyperparameters, random seed, sample count, simulation parameters)
- `code_version` (from application configuration)
- `artifacts` (synthetic dataset disclosure, confusion matrix, simulation series)
- `started_at`, `completed_at`, and execution `status`
- Child rows in `experiment_metrics` with `metric_name`, `metric_value`, `split` (`train` / `test` / `simulation`), and metadata

All built-in sample data and tabular ML runs are explicitly flagged `is_synthetic: true`. Users should complete each project's **Reproducibility Checklist** in Science Lab (sources cited, methods documented, dataset license recorded, parameters recorded, limitations stated, human reviewed) before citing findings externally.
