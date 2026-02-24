import ssl
from django.core.mail.backends.smtp import EmailBackend

class UnverifiedSSLEmailBackend(EmailBackend):

    def _get_ssl_context(self):
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        return context
