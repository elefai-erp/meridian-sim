"""Send Frappe's password-reset email in the Knowledge Bridge branding."""

import frappe
from frappe.core.doctype.user.user import User
from frappe.utils import escape_html, get_url

from meridian_sim import branding


class BrandedUser(User):
    def send_login_mail(self, subject, template, add_args, now=None, custom_template=None):
        if template != "password_reset" or custom_template:
            return super().send_login_mail(subject, template, add_args, now, custom_template)
        # Keep the word "Dear": Frappe uses it to find and redact the link in the stored copy.
        name = escape_html(self.first_name or self.last_name or "student")
        body = (
            f'<p style="margin:0 0 16px;font-size:15px;color:#132338;">Dear {name},</p>'
            + branding.paragraph("We received a request to reset the password for your Knowledge Bridge Academy "
                                 "account. Use the button below to choose a new one.")
            + branding.button("Reset your password", add_args["link"])
            + branding.callout("If you did not ask for this, you can ignore this email. Your password will stay "
                               f"as it is. You can sign in at <a href=\"{get_url('/login')}\" "
                               f"style=\"color:#1e5c83;\">{get_url('/login')}</a>.")
        )
        return frappe.sendmail(
            recipients=self.email, subject=subject,
            message=branding.render("Reset your password", "Reset your password", body, kicker="Account"),
            delayed=(not now) if now is not None else self.flags.delay_emails, retry=3,
        )
