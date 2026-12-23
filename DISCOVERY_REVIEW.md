# Radi’s World discovery refresh

This branch builds on GitHub main at 8f8692e. The PythonAnywhere site has additional routes, templates and payment code. Do not replace that deployment with this snapshot.

## Review on a copy of production

1. Back up the deployed source, database and uploaded content. Keep credentials, customer records, billing files and uploads outside Git. Compare the deployed files with the December 12 base before porting these changes.
2. Reconcile world/models.py and world/admin.py against deployed fields and permissions. The catalogue is linked from the ebook changelist. Leave existing publication, content access and payment gates in place.
3. Check the live migration graph with `python manage.py showmigrations world`. Migrations 0015 and 0016 here descend from GitHub's 0014_ebook_pdf_url. If the server has later migrations, generate new migrations from the reconciled models on staging. Review `python manage.py migrate --plan` before applying on a database copy.
4. Merge the discovery helpers and the individual rendering changes into the current template. Use the existing site language, availability flags and family filters. Expose writers, orders, history and payments links only for deployed, enabled features. Confirm no payment history link is shown when live checkout is disabled. The GitHub version lacks the standalone writer and archive pages. Move the existing writers entry out of Art only after confirming the Library link. Remove the duplicate subtitle in the deployed Through Time template.
5. Run `python manage.py check` and `python manage.py test world.test_discovery` using test settings. Run `python tools/discovery_smoke.py` from the repository root with Django and Playwright Chromium installed. CHROMIUM_PATH can specify a local Chromium executable.
6. Verify logged-out access, My List, returning to a reader, audio playback, mobile layouts, payment history permissions and print quotes on staging. Compare counts of original records. Publish only after those checks. Restore the previous code if checks fail and retain the additive metadata columns until any new values have been backed up.

## Scope

The homepage reserves Continue and daily history items before picking hero and shelf cards. Discovery matches saved and in-progress items locally. It does not transmit additional activity. Recommendations are based on matching metadata and do not track complete viewing history. The history section groups results for the selected date or the existing labelled fallback. It uses existing regional tags, so unknown regions cannot be confidently classified as African.

The catalogue links to existing records. It does not copy files, assign ISBNs, sell downloads or infer ownership. Add verified edition details in Books. Assign an Art collection and creator in Artwork. Blank collections remain accessible in More artwork.
