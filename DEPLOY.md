# Put DECISIONLAB online (Streamlit Community Cloud, free)

The code is ready. These steps need your own sign-in.

1. Open https://share.streamlit.io
2. Choose **Continue with GitHub** and sign in to the account that holds the project.
3. If GitHub asks to let Streamlit read your repositories, including private ones, read what it asks for and choose whether to allow it.
4. Press **Create app**, then choose to deploy from GitHub.
5. Fill in:
   - Repository: `sqif/DecisionLab`
   - Branch: `main`
   - Main file path: `app.py`
6. Open **Advanced settings**, set **Python version** to **3.13**, and save. No secrets are needed.
7. Press **Deploy** and wait a few minutes.
8. Copy the page's address. That is your live link.

## Who can open it

An app from a private repository starts as private: only people you allow can see it. To let an owner open it without an account, change it in the app's **Settings → Sharing** to public. That lets anyone with the link use the app. It does not make your code public. This is your choice to make.

## Check the live link

On a phone, and again on a laptop:

- The page shows the fictional demo café.
- The **Results** tab shows: Change nothing, typical profit 5,595; Raise prices 10%, typical 7,653.
- Upload `sample_data/fictional_sales.csv` under **Your business**. It should report about 10 customers lost per 100.
- Refresh the page. The demo café comes back.

Test the link in a private browser window, where you are not signed in, before sending it to anyone.

## Good to know

- Free apps sleep when nobody visits. Open the link yourself before an interview, and press the wake-up button if it appears.
- When you push a change to `main`, the live app updates.
- Menu names on Streamlit's site can change. If one differs, look for the closest match.
