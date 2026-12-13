# 0002. Noreply commit identity, private email setting, no history rewrite for PR 1

Status: Accepted
Date: 2026-12-12

## Context

- The repo is public. The owner keeps a personal email address out of it.
- Local commits use the GitHub noreply address, set with `git config --local user.email`.
- PR 1 was squash merged on the GitHub website on 2026-12-04 as `a0e1d27`. A web merge uses the account's primary email unless email privacy is on, so that commit's author is the personal address. The other commits (`bb56e71` on main, `0ff7af9` on the PR branch) use the noreply address.
- The remote branch `step-1-first-call` was deleted after the merge. `refs/pull/1/head` still points at `0ff7af9`.
- main is guarded by the active ruleset "Protect main" (id 28627192). It requires a pull request, blocks force pushes and blocks deletion. A local merge pushed straight to main is rejected, so every merge goes through a pull request on GitHub.

## Decision

1. Leave `a0e1d27` as it is. Do not rewrite main.
2. The owner turns on the GitHub email setting "Keep my email addresses private". With it on, merges done on GitHub use the noreply address. Leave "Block command line pushes that expose my email" off. Most other repos on the owner's machines still commit with the personal address, and that setting would reject their pushes.
3. Only after that setting is on, merge pull requests on GitHub (website or `gh pr merge`). Then check the merge commit author with `git log -1 --format='%h %an <%ae> %s' origin/main`.

## Options considered

### Rewrite and force push

Amend `a0e1d27` to the noreply author and force push main. Rejected. The ruleset blocks force pushes, so the owner would have to bypass or relax it first. GitHub also keeps rewritten commits reachable by SHA in cached views and pull requests, and PR 1 links the old commit. GitHub Support purges only sensitive data that rotating credentials cannot fix, so a request to purge an email address would likely be refused (an inference, not stated in the docs).

### Leave as is (chosen)

An email address is not a credential. The known risk is phishing and spam, since tools such as GoIssue scrape developer emails from GitHub. An address already exposed in a public commit should be assumed collected. Turning on email privacy stops new exposure for far less effort.

## Consequences

- The personal address stays in `a0e1d27`. Treat "GitHub alert" emails to it as suspect and open github.com directly.
- No merge happens until the privacy setting is confirmed on.
- A rewrite would now also mean changing the ruleset. Record that as a new decision if it ever happens.

## Sources

- [Removing sensitive data from a repository, GitHub Docs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)
- [Changing author info, GitHub Docs](https://docs.github.com/enterprise/2.1/user/articles/changing-author-info)
- [GoIssue, Varonis](https://www.varonis.com/blog/goissue)
- [Weaponizing SaaS notification pipelines, Cisco Talos](https://blog.talosintelligence.com/weaponizing-saas-notification-pipelines/)
- `gh pr view 1 --repo krtb/second-reader --json state,mergedAt,mergeCommit`
- `git log origin/main --format='%h %an <%ae> | %cn <%ce> %s'`
- `gh api repos/krtb/second-reader/rules/branches/main`
