
# Welcome to the Deluluversity!

It's basically a collection of links to everything I've made so it's easier for me to find them. <br>
But also, I wonder if the world wide web would be interested in what I'm interested in. <br>
Even if most of my interesting and thinking is directed towards romanticising colleges right now. And beavers. 

## Pages:
- Art: Scroll through my masterpieces. Yes. There are beavers. 
- Writings: Check out my Medium posts about the thoughts I need to release from my head and stories. Read them before I look back 4 years later and delete them out of cringe!
- Academics: Everything I've made in high school designed to clutch up on the ACT and AP tests lives here. So is my college app advice. So will everything I make that is remotely related to the academic side of college. 
- Projects: Code held together by hopes and dreams from this Github and also screen-free sidequests I touch grass with.

## Features: 
I have been thinking of ways to organize the information better beyond the existing pages and sub sections. What I ultimately decided was to put everything on its designated card on the everything page, which will be filtered to show relevant content when the user searches for a specific word.  
- Tags: Find everything related to beavers or math or MIT. 
- Search Bar: If you know exactly what you need to find, fire away! 
- Feeling Delulu: Not sure where to start? Click "I'm feeling Delulu" and see where the Deluluversity takes you!

## Newsroom feeds
The Newsroom imports Medium posts from the profile RSS feed and can import Instagram media through Meta's Instagram API. A GitHub Actions workflow checks for updates hourly, keeps imported entries in `data/social_content.json`, and rebuilds the static pages. Imported posts also appear on the Everything page with the `content-creation` tag. Each source has a separate feed with eight entries per page; use Older to browse back in time.

### Set up Instagram API access
1. Use an Instagram Creator or Business account and configure a Meta app for Instagram Login. Follow Meta's current [Instagram API documentation](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/).
2. Generate a user access token with permission to read your account's media and find the Instagram user ID returned for that account.
3. In the repository's **Settings → Secrets and variables → Actions**, add the Actions secrets `INSTAGRAM_USER_ID` and `INSTAGRAM_ACCESS_TOKEN`, and the Actions variable `INSTAGRAM_GRAPH_API_VERSION` using the API version shown in Meta's current documentation.
4. Run **Actions → Deploy static content to Pages → Run workflow** to test. Scheduled runs check hourly. Tokens expire, so renew the token in Meta and replace the secret when needed. Never put tokens in repository files.

The Medium RSS URL defaults to `https://medium.com/feed/@billy.gao`; set the Actions variable `MEDIUM_RSS_URL` if your profile feed differs. RSS only returns a recent window of posts, so older items are retained in the repository after import.

Google Photos has a separate prepared feed in `data/google_photos.json`, but is not automatically synced yet. Google's Picker flow requires a user to select photos; add selected items there using the same card fields as `data/social_content.json`. Store image files in the repository (for example under `images/newsroom/`) rather than relying on temporary Google Photos URLs. `data/social_overrides.json` lets you customize an imported item's `title`, `description`, or `tags` by its ID; `content-creation` is always retained.
