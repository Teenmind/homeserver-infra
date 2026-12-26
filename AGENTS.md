# Infrastructure changes

Read README.md, SERVER.md, PLAN.md and RUNBOOK.md before changes. Keep the
two application repositories independent. Use feature branches from updated
dev, PRs to dev and release PRs to main. Obtain approval before pushing.
Install infrastructure manually after review. Record verified results.

Use offline tests. Never start another collector or plug controller on the
live network. Reconfiguring the logger or restarting the backend changes
device ownership or relay behavior. Preserve private settings and runtime
history outside Git. Avoid public forwarding and network changes that could
disconnect SSH. Preserve rollback paths and document any activation.
