from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from erfan_project import settings


def send_email(subject, to, context, temlate_name):
    try:
        html_message = render_to_string(temlate_name, context)
        plain_message = strip_tags(html_message)
        from_email = settings.EMAIL_HOST_USER
        send_mail(subject, plain_message, from_email, [to], html_message=html_message)
    except:
        pass


