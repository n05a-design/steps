# STEPS release and package preparation

The redaction and section order follow the [published Glide v1.2.1 development release](https://github.com/n05a-design/glide-to-do/releases/tag/v1.2.1). On 30 November 2026 its published body was read via GitHub API release ID 463711619. The exact API response and body are retained in the integration evidence directory. The old GitHub release-note categories remain useful for change grouping.

Render a STEPS draft locally with `python -B scripts/render_steps_release.py --asset wheel=PATH --output PATH`. Add one `--asset KIND=PATH` per tested artifact. The renderer uses the repository product identity, version axes and license. It verifies artifact names and hashes the supplied bytes. It does not create GitHub releases or tags. Internal preview download links are versioned for the future draft and become usable only after the assets are uploaded in a separately authorized release operation.

Use the local development target `python -m pip wheel . --no-deps --wheel-dir DIR` and install the wheel in an isolated directory. Run both headless and Tk desktop checks outside the source tree. The macOS developer bundler includes both framework manifests, portable guides, the offline catalog and its six assets. Its existing bundle verifier compares bundled resource hashes. Validate native package signing, installer or portable package execution and project updates on each platform where an artifact will be offered.

Use the musical acceptance workflow and the [integration manifest](../../../GLIDE_INTEGRATION_MANIFEST.json) before release. Local packaging, human acceptance, creation of a GitHub draft and publication are distinct steps.
