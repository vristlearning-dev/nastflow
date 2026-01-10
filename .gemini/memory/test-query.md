```
/git:workflow-test ok as you can see i have some unstaged and untracked file, so i want to
  automate two things safely.
  1. first either commit all the unstaged and all scoped untracked using scoped small commit
  then copy all commits to their respective branch.
  2. stash the all the curret snapshot and first perform cleaning of the scoped branches to
  check all pending commit that need to be copy to their scoped branch.
  ```