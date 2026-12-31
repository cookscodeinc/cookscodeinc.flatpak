==================================
cookscodeinc flatpak Release Notes
==================================

.. contents:: Topics

v1.0.0
======

Release Summary
---------------

This is the initial release of the cookscodeinc.flatpak collection. Ansible roles for managing Flatpak packages.

Minor Changes
-------------

- Add Molecule role contract scenarios and opt-in disposable-target runtime tests.
- Mirror validated Galaxy collection archives and checksums to GitHub Releases when enabled.
- Preview project documentation locally with Docker Compose and live reload.
- Reconcile shared development tooling, protected CLA storage, documentation, and Galaxy publication.
- Use the shared Cook's Code spelling dictionary and align development dependencies with the collection template.

Breaking Changes / Porting Guide
--------------------------------

- Use the cookscodeinc namespace and updated fully qualified collection names.

Bugfixes
--------

- Keep Ansible lint dependencies compatible with Python 3.11.
