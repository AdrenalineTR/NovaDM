# Windows code signing policy

Windows installers and CI artifacts are currently unsigned. NovaDM has no approved SignPath signing service at present. A checksum detects a mismatch with the published file but cannot authenticate the publisher by itself.

## Release procedure

1. The maintainer (AdrenalineTR) reviews source, dependencies, workflow changes and test results for the exact commit to release. The build runs with read-only repository permissions. It cannot publish releases or access a signing key.
2. Before enabling signing, establish a provider and verify the publisher certificate. Pin the lowercase SHA-256 of its DER bytes in NovaDM/updater.py through a reviewed change. Never take this pin from update metadata. Keep signing credentials out of source, pull requests and artifacts.
3. Require explicit maintainer approval for signing a successful build tied to the reviewed commit. Verify the final installer on Windows with SignTool, including its trust chain, timestamp, product, file version and expected signer. Test upgrade, uninstall and browser integration on Windows 10 and 11 x64.
4. Compute checksums after signing. Publish the verified file as NovaDM-Setup-X.Y.Z-x64.exe on a stable GitHub Release tagged vX.Y.Z. Link the reviewed commit and document the signing provider and signer after approval.
5. Until a trusted pin is shipped, users must install manually. Plan certificate rotation in advance. If trust is lost, halt signing and distribution, request revocation and publish recovery instructions before resuming.

## Proposed SignPath arrangement (pending approval)

The project is preparing an application. This statement will apply only to releases signed after acceptance: Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

* Source committer, reviewer and release approver for this individual project: [AdrenalineTR](https://github.com/AdrenalineTR). There is no independent second reviewer.
* Before enabling signing, require multi-factor authentication for repository and signing access. The maintainer must manually approve every signing request and inspect any reported signing incident.
* [Privacy policy for Windows and extensions](PRIVACY.md)
