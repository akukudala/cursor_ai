# Engineering Workflow

We work in two-week sprints. Sprint planning is Monday morning, retro is the following Friday afternoon. Tickets live in Jira under the project that matches your team (ask your manager for the board).

Code review: every PR needs one approval from a code owner. Use draft PRs early — don't wait until you think it's perfect. The deploy runbook lives in the engineering handbook under "Deploy" and the on-call rotation is managed in PagerDuty.

For incidents, we follow a blameless postmortem process. If you're on call and something breaks, page the incident commander for the affected service and open an incident channel in Slack named #inc-<short-description>.

GitHub is the source of truth for code. Slack is the source of truth for decisions. If it matters, write it down — in a PR description, a design doc, or a Slack thread that gets summarized in the weekly digest.
