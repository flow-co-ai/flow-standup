<!-- modifiedTime: 2026-12-14T14:01:44.950Z -->
# Prestige Sleep — Build Tasks (per department)

Dec 14, 2026 · @Sohib Boundaoui

## Engagement

**Start Dec 10, 2026 · 3-month term to Mar 10, 2027 · $1,300/mo billed on the 10th.** Google Ads budget $700/mo (about $23/day), paid direct to Google on the client's card. Lanes: Admin (Nacer), Web + SEO (Hashir), Ads (Khurram / Raheel / Hamza), CRM: eCW sync (Ahmed / Ali). No Meta or Video lane this term.

**Measured on new sleep patients booked from Google, not clicks or calls.** Today: 20–25 new patients/mo, about 60% Google and 40% Zocdoc, on one Monday half-day clinic. PA joined, NP being hired. Target: 50 new patients/mo. Source of truth: the eCW schedule, once the sync is live. Client POC is Sohib; Dr. Nasir's answers and access go through Nacer.

**Client:** Dr. Junaid Nasir, owner, board-certified sleep medicine (full-time nephrologist elsewhere). Prestige Sleep and Wellness LLC, 601A Professional Dr, Ste 235, Lawrenceville, GA 30046 · (470) 464-8991 · prestigesleeps.com (WordPress + Elementor on Hostinger). EHR is eClinicalWorks. Phones answered by a medical assistant shared with the nephrology office. BAA signed Dec 12.

**⛔ = launch blocker** (blocks go-live, breaks attribution, or risks a HIPAA or Google policy violation).

**Rules for all ad, web and GBP copy:**

- No patient data to Google: no form-field values in tags or URLs, Enhanced Conversions for leads off, no Customer Match, no remarketing lists (Google's health policy for personalized ads)
- No GLP-1, semaglutide, tirzepatide or weight-loss drug terms in ads, keywords or any ad landing page. Ad landing pages stay sleep-only
- No "best", "#1" or "top" claims and no outcome promises. "Board-certified in sleep medicine" is accurate and usable
- No wording that reads as paid research ("study participants", "enroll", "get paid"). His past Meta leads thought the sleep study was a paid research study. Lead with "home sleep test"
- Prestige Sleep and Prestige Balance stay separate: no wellness or weight-loss categories, services or posts on the Prestige Sleep GBP, and each GBP links only to its own site
- GBP review replies never confirm someone is a patient
- No patient names or details in WhatsApp, email or Monday. eCW data lives only in GHL with HIPAA mode on
- Client-facing language stays plain, no jargon

## Admin

**Lead:** Nacer (Ops) · Sohib (Account)

**▸ Kickoff + comms** · Month 1 (week of Dec 14)

- Onboarding email + Getting Started sheet (access list + 6 questions, answered in the email thread) sent Dec 14; first invoice sent the same day. Next invoices Jan 10 and Feb 10
- WhatsApp group: Dr. Nasir, Sohib, Nacer, Hashir, Khurram. Pin the no-patient-data rule
- 30-min kickoff call: walk his 6 answers, lock the always-say / never-say list, confirm service order and the booking button
- Weekly WhatsApp note on what shipped, plain language

**▸ Access + credentials** · Month 1 ⛔

- Google Ads admin, GBP manager (Prestige Sleep), Search Console full, GA4/GTM admin if they exist (audit found no tags on the site, expect none), WordPress admin, Hostinger account sharing, domain registrar if outside Hostinger, photos and videos folder. All to admin@flowco.ai
- Each lane confirms its own access works within 24h and flags gaps in WhatsApp
- eClinicalWorks API: client turns on FHIR APIs (Admin → Product Activation) and sends the 6-digit practice code; CRM sends him our app activation code to add under Backend Services Apps and activate. No Zocdoc access or patient lists needed
- Target: all access in by Dec 21

**▸ Site-edit ownership** · Month 1 ⛔

- Dr. Nasir edits the site himself (Elementor, connected to Claude/Codex via MCP). A plugin he added blanked the homepage around Dec 9. Get his answer to Q5: who edits which pages
- Agree in writing in WhatsApp: no plugin installs without telling Web; Web backs up before every change

**▸ Monthly report** · Months 1–3, on the 10th

- Google Ads calls, forms and spend; cost per call and per form; GBP calls, direction requests and website clicks; rankings on money keywords; pages shipped
- New sleep patients by source from the eCW sync. Until it's live, ask Dr. Nasir for counts (Google, Zocdoc, referral), no names
- Jan 10 = baseline + setup. Feb 10 = first full month of the rebuilt campaign

**▸ 3-month review** · Month 3 (book for the week of Mar 1)

- Results against baseline: new patients/mo and cost per booked patient
- Scope next term with Sohib (see Out of scope). He said he'd move to a fuller package after 3 months

*Needs:* access + 6 answers (client) · *Done =* access verified, kickoff held, reports on the 10th, review booked.

## Web + SEO

**Lead:** Hashir

**▸ Site health + tracking** · Month 1 ⛔

- Full backup before any change (client edits live)
- Plugin audit: confirm the plugin that blanked the homepage is gone; review LiteSpeed cache settings (homepage served blank from cache on Dec 9) and purge rules
- GTM container + GA4 property owned by the client's Google account, admin@flowco.ai as admin. Turn off Google Signals
- GA4 key events: phone-link clicks, form submits (thank-you state), booking-link clicks (Zocdoc or whatever Q3 picks). Hand conversion IDs to Ads
- ⛔ No form-field values in the dataLayer, URLs or event parameters; confirm forms don't put names or emails in query strings
- Form test: submit, office email arrives, confirmation shows, spam protection on. Forms carry UTM + gclid in hidden fields to GHL for the sync's source matching (never sent to Google)
- Search Console: domain property, sitemap submitted, indexing checked (site rebuilt 2–3 months ago, GBP switched to it \~Dec 1)
- Click-to-call (470) 464-8991 in the header on every page

**▸ GBP: Prestige Sleep** · Month 1, then weekly

- Primary category Sleep clinic; secondary categories sleep-related only. No weight-loss or wellness categories (those belong to the Prestige Balance GBP)
- Fill every field: services (home sleep test, sleep apnea treatment, CPAP setup and supplies, DOT/CDL sleep apnea testing), full insurance list from Q2 (site lists 5, he takes 10+), hours, appointment link, attributes, opening date
- Website link = prestigesleeps.com with UTM (utm\_source=google, utm\_medium=organic, utm\_campaign=gbp)
- Seed FAQs: Medicare accepted, insurance list, how a home sleep test works, DOT drivers
- Photos from his shared folder: exterior, entrance, office, team, equipment
- Weekly post, sleep-only rotation: home sleep test, sleep apnea signs, CPAP, DOT drivers, insurance and Medicare
- Review replies within 48h, never confirming patient status. Review-request link printed for the front desk (automation is next term)
- Prestige Balance GBP (created early Dec, same address): different name, categories and website. Check Prestige Sleep isn't filtered as a duplicate in the map pack
- Citations with matching name, address and phone, linked to prestigesleeps.com: Zocdoc, Healthgrades, WebMD, Vitals, NPPES, Apple Business Connect, Bing Places

**▸ Service pages** · Month 1 (first two) → Month 2

- Order: ⛔ Home sleep test, Sleep apnea treatment (Month 1, before ads launch) → CPAP setup and supplies, DOT/CDL sleep apnea testing, Insurance and Medicare (Month 2). Order confirmed on the sales call: home sleep testing first, then CPAP
- Each page: title + H1 match the ad keyword ("Home Sleep Test in Lawrenceville, GA"); call + book above the fold; insurance block; how it works in 3 steps; board-certified sleep physician block; FAQ block with FAQPage schema; real office photos
- Booking button per Q3; every option tracked
- Self-pay home sleep test price shown only if Q2 says yes (Georgia range $189–$372 on [MDsave](https://www.mdsave.com/procedures/sleep-test-home-study/d784ffc4/georgia))
- No weight-loss drug mentions on any page ads point to
- Insurance list updated sitewide
- Schema: MedicalClinic + Physician on home and contact pages

**▸ Local SEO + content** · Months 2–3

- Keyword map: one page per intent (home sleep test, sleep apnea doctor, sleep doctor, CPAP supplies, DOT sleep apnea test) × Lawrenceville / Gwinnett / near me; share the list with Ads
- Competitor recon (pages, GBP categories, reviews, ads): Gwinnett Pulmonary & Sleep (631 Professional Dr, Ste 350, same street; also Duluth and Snellville), Sleep & Sinus Centers of Georgia (Lawrenceville offices, heavy blog output), Northside Hospital Gwinnett and Piedmont sleep services
- Location pages only after service pages are live: 2–3 from Dacula, Snellville, Lilburn, Buford, Duluth, Suwanee, Grayson, Loganville, picked from his Q4 answer. Real directions (GA-316, GA-20, Sugarloaf Pkwy, near Northside Hospital Gwinnett off W Pike St), no doorway copy
- AEO: direct answer first on every page; reuse his existing FAQ content
- Monthly rank check: sleep doctor Lawrenceville (top 3 in the map pack today), sleep apnea doctor, home sleep test near me

*Needs:* access, photos, insurance list, booking choice (Admin/client) · conversion IDs (Ads) · *Done =* tracking proven, GBP complete and posting weekly, 5 service pages live and indexed, rankings in the monthly report.

## Ads: Google

**Lead:** Khurram (client) · Raheel (structure, budget, access) · Hamza (build + optimization)

**▸ Account audit** · Month 1 (week 1)

- Pull 90 days: search terms, keywords, locations, devices, hours, calls. Note what drove calls. He built it himself with AI help, basic Search, about $10/day
- Confirm billing on his card, advertiser verification done, no policy disapprovals
- Turn off auto-apply recommendations
- Leave the current campaign running until the rebuild launches. Budget moves to $700/mo at launch

**▸ Conversion tracking** · Month 1 ⛔

- Primary: calls from ads 60s+ (call asset, Google forwarding number), calls from the website (via GTM, Google forwarding number), form submits. Secondary: booking-link and phone-link clicks
- ⛔ Enhanced Conversions for leads off, no Customer Match, no remarketing audiences
- Link GA4; add the Prestige Sleep GBP as the location asset
- Test each conversion with a live call and a test form before launch

**▸ Campaign rebuild** · Month 1 (launch once the Home sleep test page is live)

- One Search campaign, $23/day. Two ad groups to start: Home sleep test, Sleep apnea doctor. Add CPAP or DOT ad groups in Month 2 only if budget allows
- Exact + phrase only, no broad
- Seed keywords (validate in Keyword Planner and against Web's keyword map): home sleep test, at home sleep study, sleep apnea test, sleep apnea doctor, sleep doctor near me, sleep specialist near me, sleep doctor Lawrenceville, sleep apnea doctor Gwinnett
- Negative seed: free, cheap, how to, app, watch, device, buy online, jobs, careers, technician, salary, school, research, clinical trial, paid study, participants, mattress, pillow, melatonin, sleep aid, mouthguard, dentist, pediatric/child (unless he sees kids), weight-loss drug names
- Location: radius around 601A Professional Dr (start \~15 mi, adjust to Q4), Presence only
- Ad schedule = hours the phone is answered (Q3)
- RSAs: headline mirrors the keyword and page H1; use "Board-Certified Sleep Medicine", "Medicare and Most Insurance Accepted", "Test at Home, in Your Own Bed". Call, location, sitelink (service pages) and callout assets
- Final URLs = service pages, never the homepage
- Bidding: Maximize conversions once tracking is verified

**▸ Optimization** · Months 2–3

- Weekly search-term pruning; negatives added
- Two weeks to settle, then pause keywords and ads with spend and no conversions
- Cost per call and per form in the monthly report; Admin matches it to his new-patient count
- Message-match check with Web whenever a page or ad changes
- Budget increases only on Dr. Nasir's OK and confirmed capacity
- No Performance Max or Display this term

*Needs:* Home sleep test + Sleep apnea pages and GTM/GA4 (Web) · access, phone hours, service area (Admin/client) · *Done =* one tight Search campaign on exact and phrase, every call and form counted with no patient data, cost per call reported monthly.

## CRM: eCW sync

**Lead:** Ahmed (Innovasouls) · Ali

**▸ Integration path** · Month 1

- Day one: register our app on the eCW developer portal (fhir.eclinicalworks.com/ecwopendev) as Backend Services, RS384 key + JWKS URL. Approval has lead time. Send the activation code to Admin for the client
- eCW's certified FHIR API has no Appointment or Schedule resource. Use Encounter for completed visits. For booked appointments, price an HL7 SIU scheduling feed or the healow Scheduling API with eCW, and bring the cost to Sohib before ordering. Read-only either way
- Fields pulled: appointment date, type, provider, status (scheduled, completed, no-show, canceled), new vs established, phone + email for matching only. Never clinical notes, results, diagnoses or insurance IDs

**▸ Sync + source matching** · Months 1–2 ⛔

- GHL sub-account with HIPAA mode on (HighLevel BAA in place). Sync and reporting only this term
- Daily pull: each new appointment becomes a contact + opportunity in GHL
- Match each appointment to its source: Google Ads call (forwarding-number caller ID), website form (UTM + gclid from Web), GBP call, Zocdoc, referral. No match = Unknown
- Validate against 5 recent appointments with Dr. Nasir's office before anything is reported
- ⛔ Nothing from eCW goes back to Google or Meta: no offline conversion import of booked patients this term (BAA 3.5)
- No messages to patients from GHL this term (BAA 3.4)

**▸ Reporting** · Months 2–3

- Monthly: new patients by source, home sleep tests booked vs completed, cost per booked patient for Google Ads
- Feed the numbers to Nacer for the report on the 10th

*Needs:* FHIR APIs on + practice code + our app activated (Admin/client) · hidden UTM/gclid fields on forms (Web) · forwarding-number call data (Ads) · *Done =* every new appointment in GHL with a source, and the monthly report shows booked patients by channel.

## Out of scope this term

Scoped at the 3-month review, not built now:

- GHL patient-facing automations: tracked lines, missed-call text-back, after-hours reply, review requests, follow-up (today it's an Excel sheet)
- Owner dashboard
- Meta ads, including online home sleep test sales across Georgia. His earlier Meta lead ads failed on the paid-research confusion
- Video and content shoots
- Prestige Balance (wellness, weight loss) and any online store for tests or CPAP supplies

## Sequence at a glance

|  | Month 1 (Dec 10–Jan 10) | Month 2 (Jan 10–Feb 10) | Month 3 (Feb 10–Mar 10) |
| --- | --- | --- | --- |
| Admin | Access ⛔ · kickoff · site-edit ownership ⛔ · Jan 10 baseline report | Feb 10 report | Review + next-term scope |
| Web + SEO | Tracking ⛔ · GBP complete · Home sleep test + Sleep apnea pages ⛔ · hidden UTM/gclid fields | CPAP, DOT, Insurance pages · citations · weekly posts | Location pages · content · rank push |
| Google Ads | Audit · conversions ⛔ · rebuild live | Prune · cut losers · add an ad group if budget allows | Optimize on cost per booked patient · ramp only if approved |
| CRM: eCW sync | App registered · FHIR on + app activated · schedule feed priced | Sync live ⛔ · source matching validated | New patients by source in the report |

**Do not launch the rebuilt campaign until:** access verified · every conversion tested with a live call and a test form · no patient data in tags (Enhanced Conversions off, no field values) · Home sleep test page live with call + book above the fold · ad schedule matches phone hours · location set to Presence only · negatives seeded.

## Client to-do (Nacer collects)

**Access:** Google Ads · GBP (Prestige Sleep) · Search Console · GA4/GTM if any · WordPress · Hostinger · domain registrar if outside Hostinger · eClinicalWorks FHIR APIs on + practice code, then our app activated · photos and videos folder. All to admin@flowco.ai.

**Answers (Getting Started sheet):** capacity and PA/NP start dates · insurance list and self-pay price · booking button and phone hours · service area and telehealth · who edits the site · always/never-say list.

**Data:** new sleep patients by source each month (counts only).

**Time:** 30-min kickoff this week · monthly review on the 10th · 3-month review the week of Mar 1.