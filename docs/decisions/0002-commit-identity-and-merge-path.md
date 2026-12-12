# 0002. Noreply commit identity, local merges, no history rewrite for PR 1

Status: Accepted
Date: 2026-12-12

## Context

- The repo is public. The owner keeps a personal email address out of it.
- Local commits use the GitHub noreply address, set with `git config --local user.email`.
- PR 1 was squash merged on the GitHub website on 2026-12-04 as `a0e1d27`. A web merge uses the account's primary email, so that commit's author is the personal address. The other commits (`bb56e71` on main, `0ff7af9` on the PR branch) use the noreply address.
- The remote branch `step-1-first-call` was deleted after the merge. `refs/pull/1/head` still points at `0ff7af9`.

## Decision

1. Leave `a0e1d27` as it is. Do not rewrite main.
2. Merge future pull requests locally with `git merge --no-ff`, check authors with `git log`, then push. Do not use the website merge button or `gh pr merge`.
3. The owner turns on two GitHub email settings, "Keep my email addresses private" and "Block command line pushes that expose my email".

## Options considered

### Rewrite and force push

Amend `a0e1d27` to the noreply author on a side branch, then `git push --force-with-lease=main:a0e1d27 origin <branch>:main`. Rejected. GitHub keeps rewritten commits reachable by SHA in cached views and pull requests, and PR 1 links the old commit. GitHub Support purges only sensitive data that rotating credentials cannot fix, so a request to purge an email address would likely be refused (an inference, not stated in the docs). The rewrite also force pushes the main branch of a portfolio repo.

### Leave as is (chosen)

An email address is not a credential. The known risk is phishing and spam, since tools such as GoIssue scrape developer emails from GitHub. An address already exposed in a public commit should be assumed collected. Fixing the merge path stops new exposure for far less effort.

## Consequences

- The personal address stays in `a0e1d27`. Treat "GitHub alert" emails to it as suspect and open github.com directly.
- Every merge goes through the local steps above. Check `git log -2 --format='%h %an <%ae> %s'` before pushing.
- If the owner later decides to rewrite, the plan under "Rewrite and force push" still applies.

## Sources

- [Removing sensitive data from a repository, GitHub Docs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)
- [Changing author info, GitHub Docs](https://docs.github.com/enterprise/2.1/user/articles/changing-author-info)
- [GoIssue, Varonis](https://www.varonis.com/blog/goissue)
- [Weaponizing SaaS notification pipelines, Cisco Talos](https://blog.talosintelligence.com/weaponizing-saas-notification-pipelines/)
- `gh pr view 1 --repo krtb/second-reader --json state,mergedAt,mergeCommit`
- `git log origin/main --format='%h %an <%ae> | %cn <%ce> %s'`
