# ParaMat — Print Conditions

Search or scan a filament to see reported settings, source counts and available
ranges. Confirm both normal and first-layer nozzle and bed settings and select your actual plate. Keep the matching machine preset in the slicer. The coupon diagram illustrates
geometry while numerical strength estimates are under review. Optional
export writes **OpenSpool 1.0 JSON/NDEF** to compatible **NTAG215/216** tags
through Chrome/Android Web NFC. ParaMat does not currently emit OpenPrintTag or
OpenTag3D records.

**Live:** https://paramat3d.com/

The published data.json reports catalog size in totals.products. Settings are
starting values for calibration. Single-source materials are flagged.
See [NOTICE.md](NOTICE.md) for data attribution.

### Reading this edition

- Check `evidence_hold` before using a record. Resolve conflicting material identities or source ranges first.
- A missing `noz` or `bed` may still have bounds. A range supplies no preferred setpoint. Check the brand, grade, printer and selected plate.
- `source_material` preserves the Open Filament Database type where identified. `ofd_profile` and `ofd_material_profile` point to pinned sources.
- Read `totals.evidence_edition` to identify this projection. A catalog entry does not establish mechanical strength, qualification or training rights.

Tag-format references:

- [OpenSpool](https://github.com/spuder/OpenSpool)
- [OpenPrintTag](https://specs.openprinttag.org/) — separate NFC-V/ISO 15693
  CBOR/NDEF path, not currently emitted
- [OpenTag3D](https://opentag3d.info/spec.html) — separate binary NDEF format,
  not currently emitted

## License

Code: [MIT](LICENSE) · Data: [CC BY 4.0](DATA_LICENSE.md) · Upstream attribution: [NOTICE.md](NOTICE.md)

## Research files and participation

[Three original 3MFs and reproducible elastic comparison](https://paramat3d.com/design-study#lab) · [Holiday project update](https://paramat3d.com/holiday-update)

ASTM International’s [Committee F42](https://mcsdocs.astm.org/committee-documents/F42_Brochure_August2021.pdf) invites input on new and revised additive manufacturing standards. We openly offer the findings of these studies, including conflicting results and limitations, to inform those efforts. All ParaMat3D work is independently undertaken by Sunnyday Technologies. At this time, no ParaMat3D work is sponsored, supported or endorsed by ASTM International, NIST or any other outside organization.

The two tensile shapes are research concepts only. Neither has demonstrated equivalence to a standard specimen. We welcome results that challenge the hypothesis, including failed attempts. The older machine API may omit a hold. Consult the catalog before using settings.
