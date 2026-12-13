# Source Verification Report

**Project:** Mental Wellness Crisis Response SOP Pipeline<br>
**Review date:** 2026-12-11

This report distinguishes facts checked against primary sources from metadata that remains unverified. A source's presence in the knowledge base does not make it an approved protocol. Only `PFA-SUPPORT-001` is currently used by the pipeline, and it remains an unapproved local draft.

## Status definitions

- **`verified`**: The relevant bibliographic fields and the limited claim attributed to the source were checked against an accessible primary source.
- **`partially_verified`**: Some source identity or page metadata was confirmed, but listed fields and claims remain unverified. Do not rely on those unverified details.
- **`unverified`**: The referenced primary source could not be inspected sufficiently to validate its metadata or claim. The loader rejects procedures that cite such a source.
- **`draft_unapproved`**: A local procedure has no institutional, clinical, or legal approval. It must not be presented as an authoritative or approved protocol.

## Source summary

| ID | Source | Status | What this review established | Unresolved items |
|---|---|---|---|---|
| `WHO-PFA-2011` | *Psychological first aid: Guide for field workers* | `verified` | WHO publication record and linked WHO IRIS PDF; 2011-10-02; Chapter 3.3 and printed page 18 | No remaining bibliographic fields for the narrow PFA claim used by this draft |
| `INDIA-MHA-2017` | Mental Healthcare Act, 2017, Section 115 | `unverified` | No official Act document could be retrieved or inspected. The supplied India Code PDF timed out; the Legislative Department page exposed only an empty JavaScript shell and its document API failed | Exact official title, Act number/year, issuer, date, statutory wording, printed/PDF page, and document content |
| `INDIA-TELEMANAS` | Tele MANAS official portal | `partially_verified` | Portal returned a page titled “Tele MANAS”; delivered HTML metadata names MoHFW and describes a national helpline initiative | Publication/update date, live service details, numbers, operating hours, referral pathways, and JavaScript-rendered content |

## 1. WHO Psychological First Aid guide

- **Official title:** *Psychological first aid: Guide for field workers*
- **Issuing/editorial organizations:** World Health Organization (WHO), War Trauma Foundation, and World Vision International (the WHO record identifies these as editors)
- **Publication date:** 2011-10-02 (shown on the official WHO publication record)
- **Relevant location:** Chapter 3.3, “Action principles of PFA - look, listen and link”; the PDF table of contents lists printed page 18. The downloaded PDF places the chapter text on PDF page 25.
- **Official record:** <https://www.who.int/publications/i/item/9789241548205>
- **Official PDF:** <https://iris.who.int/server/api/core/bitstreams/e7e129fb-b306-496d-84a5-67bb70abc130/content>
- **Evidence checked:** On 2026-12-11, the WHO record was fetched and confirmed the title, publication date, editors, ISBN `9789241548205`, and PDF download link. The linked official WHO IRIS PDF was downloaded and text-extracted. Its table of contents lists Chapter 3.3 on printed page 18; the chapter heading and “look, listen and link” content were present on PDF page 25.
- **Scope of support:** The WHO overview describes PFA as humane, supportive, practical help for people suffering after extremely distressing events, respecting dignity, culture, and abilities. Chapter 3.3 supports the limited “look, listen, link” framing used in `PFA-SUPPORT-001`.
- **Not supported:** This guide is not evidence for a clinical diagnosis, a suicide-risk classification, an emergency-dispatch procedure, or an India-specific legal requirement. No such attribution should be made.
- **Status:** `verified` for the above bibliographic details and narrow PFA claim.

## 2. India Mental Healthcare Act, 2017, Section 115

- **Metadata currently in `sources.json`:** “The Mental Healthcare Act, 2017,” Government of India, date `2017-04-07`, and a Section 115 description. These remain prior, unverified metadata, not confirmed facts; no printed or PDF page is recorded.
- **User-supplied primary-source PDF URL:** <https://upload.indiacode.nic.in/showfile?actid=AC_CEN_12_13_00024_201710_1517807327874&filename=a2017-10.pdf&type=actfile>
- **Earlier India Code attempts:** The separate `https://www.indiacode.nic.in/bitstream/123456789/2249/1/A2017-10.pdf` candidate and record route returned HTTP 403 through web retrieval; direct requests timed out. These historical results do not describe the user-supplied `upload.indiacode.nic.in` URL below.
- **Alternative official source attempted:** The Government of India's e-Gazette homepage, <https://egazette.gov.in/Default.aspx>, was accessible. Its “Acts” keyword search displayed recent 2025–2026 records, but did not locate the 2017 Act. The linked historical routes `https://egazette.gov.in/SearchMenu.aspx`, `https://egazette.gov.in/RecentUploads.aspx?Category=1`, and `https://egazette.gov.in/GazetteDirectory.aspx` resolved to `https://egazette.gov.in/error.aspx` with a page-not-found response. No original Gazette PDF or statutory text was retrieved.
- **Legislative Department attempt:** The web retrieval service returned HTTP 403 for the targeted Act page, <https://www.legislative.gov.in/actsofparliamentfromtheyear/mental-healthcare-act-2017/>. A direct HTTP request returned HTTP 200 for a JavaScript application shell (8,921 bytes) with no Act title, statutory text, or PDF link in the returned HTML. The homepage returned HTTP 200 but exposed no usable Act copy. The Act itself was not inspected.
- **Follow-up access checks (2026-12-11):** A direct `curl.exe` request to the supplied PDF URL exited 28 with HTTP `000` and zero bytes because a connection to `upload.indiacode.nic.in:443` could not be established. The integrated browser remained on a Chrome connection-error page, and web retrieval reported a transport-level DNS/connection/TLS failure. The `www.indiacode.nic.in` `showfile` variant and the `handle/123456789/2249` record each timed out after 40 seconds with zero bytes. The Legislative Department listing returned HTTP 200 but only an 8,921-byte JavaScript shell with no Act text or PDF link; the browser displayed an empty heading and an error alert. The e-Gazette homepage returned HTTP 200 and 66,209 bytes of HTML via direct `curl.exe`, but browser and web retrieval timed out; its official `SearchMenu.aspx`, `RecentUploads.aspx?Category=1`, and `GazetteDirectory.aspx` links redirected to `error.aspx`. No Act text or PDF was retrieved from these routes.
- **Search results:** General search-engine results were not treated as legal evidence; they did not provide an accessible official Act document.
- **Status:** `unverified`. The exact official title, Act number/year, issuing authority, assent/publication date, both Section 115 subsections, printed page 47, PDF page, and document content remain unverified. The URL supplied by the user is retained as the candidate official locator, but its content could not be accessed. No search snippet or third-party summary was used to upgrade this status.
- **Use in this project:** No current procedure cites this source. The pipeline does not rely on this record for routing, clinical guidance, or emergency instructions.
- **Action to upgrade:** Obtain and inspect the actual Act from an accessible official India Code, e-Gazette, or Legislative Department document URL. Confirm the title, Act number/year, authority, assent/publication date, exact wording of both Section 115 subsections, and printed/PDF page; record the precise official URL and retrieval date. Do not infer wording, page, or legal effect. The page number `47` specified in the request was not independently checked and is not recorded as verified.

## 3. Tele MANAS portal

- **Portal title returned:** “Tele MANAS”
- **Authority evidence:** The delivered portal HTML metadata identifies the Ministry of Health and Family Welfare, Government of India.
- **Portal URL:** <https://telemanas.mohfw.gov.in/about/tele-manas>
- **What was fetched:** The URL returned an HTML page with the title “Tele MANAS” and metadata describing a national mental-health helpline initiative. The page is a JavaScript application; its service content was not inspected in this review.
- **Date / page:** No publication or last-updated date was exposed in the fetched HTML; pagination is not applicable.
- **Status:** `partially_verified` for the page title, domain, and delivered metadata only.
- **Not verified:** Current service operation, helpline numbers, availability hours, referral pathways, or the portal's rendered content. Do not repeat numbers or operational instructions based on this entry.
- **Use in this project:** No procedure currently cites this source. It does not authorize or substantiate any response generated by this pipeline.

## 4. Local procedure and enforcement

### `PFA-SUPPORT-001`

- **File:** `knowledge_base/procedures/pfa_support.json`
- **Origin/status:** `locally_adapted_draft` / `draft_unapproved`
- **Risk categories:** `low` and `moderate` only
- **Source:** `WHO-PFA-2011` only
- **Human approval:** Required (`requires_human_approval: true`)
- **Scope:** A small local adaptation of the WHO PFA “look, listen, link” action principles. This is not a verbatim WHO protocol and is not approved by an institution.

The Pydantic schema fixes `approval_status` to `draft_unapproved` and requires human approval. `ProcedureLoader` and `SOPRetrievalAgent` reject procedures citing a source with status `unverified`; partially verified sources may be loaded, but their unverified fields remain explicit. WHO-only procedures mapped to `high` or `undetermined` are rejected. The current procedure is restricted to `low`/`moderate`; high and undetermined scenarios have no applicable procedure and fail safety validation.

## Sources

- `knowledge_base/sources/sources.json`
- `knowledge_base/procedures/pfa_support.json`
- `knowledge_base/source_loader.py`
- `knowledge_base/procedure_loader.py`
- `agents/sop_retrieval_agent.py`
- `agents/response_agent.py`
- `agents/safety_validator.py`
