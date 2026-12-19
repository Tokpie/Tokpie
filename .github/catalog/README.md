# Updating the founder tools list

Only the profile repository can edit this README. The scheduled job checks the public tools directory and the successful push checks for the current main commit of Tokpie/crypto-founder-skills. It reads public metadata as plain text. It never checks out a third-party repository or runs skill code. Entries are appended in the order they appear on the website. A missing, renamed, invalid or duplicate entry stops publication.

Publish a regular skills/<slug>/SKILL.md with matching name, a short plain English description, a Markdown heading and useful instructions. Optional metadata keys catalog-name, catalog-input and catalog-action can supply concise display text. The first description sentence is the public summary. Avoid links and Markdown in these fields.

Use the Actions tab to inspect or manually run Sync released founder tools on main. If the directory is still updating the next scheduled check retries. A no-op run creates no commit. Pull requests have read access only. Only the publish job uses the temporary profile repository token, with a check on the expected README blob. Disable the workflow before reverting a profile entry. Remember that GitHub may suspend scheduled jobs in inactive public repositories.
