# REIVAL — setup GitHub Profile

## 1. Create the profile repository

On GitHub, open https://github.com/new, set the repository name to
`icebear740`, visibility to Public, and initialize with a README.
If the repository already exists, use it instead of creating another one.

## 2. Install the profile

Extract this ZIP. Copy the package contents (including the hidden
`.github` directory) into your local clone of the profile repository.
You can omit this SETUP.md file from the repo.

Example using Git Bash, assuming the package was extracted into a
directory named `reival-profile` next to the cloned repository:

```bash
git clone https://github.com/icebear740/icebear740.git
cd icebear740
cp -r ../reival-profile/assets .
mkdir -p .github/workflows
cp ../reival-profile/.github/workflows/contribution-snake.yml .github/workflows/
cp ../reival-profile/README.md .
git status
git add README.md assets .github/workflows/contribution-snake.yml
git commit -m "feat: redesign developer profile"
git push
```

If a README already exists, back it up before replacing it.

## 3. Generate contribution animation

Open your profile repository, select Actions, then Contribution animation,
and Run workflow on the default branch. The workflow replaces the neutral
placeholder SVG assets with the generated light and dark animations.
It runs once daily after that, subject to GitHub scheduled workflow policies.

If it cannot push, inspect the run log and review repository or organization
Actions policies and branch protection. The job requests contents: write
only, and should not require a personal access token. Do not disable unrelated
security controls just to run it.

No generated contribution counts are hardcoded. Native GitHub profile
statistics remain visible under the README.

## 4. Final touches

- Check both GitHub light and dark themes.
- Confirm portfolio URL and project names, and add LinkedIn if desired.
- Replace default profile photo with your own photo or avatar.
- Select the six repositories that best represent your work.
- Keep employer-private material and sensitive details out of the public README.

The banner has a subtle animated cursor; rendering depends on GitHub's image
handling and reduced-motion preferences. Skill icons are loaded from
skillicons.dev; if that service is down the alt text remains. The GitHub
Actions workflow uses third-party Platane/snk; review and pin action versions
to trusted commit SHAs if you require stricter supply-chain control.

References:
- https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme
- https://github.com/Platane/snk
- https://github.com/actions/checkout
