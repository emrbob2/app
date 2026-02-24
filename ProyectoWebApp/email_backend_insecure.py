import ssl
import smtplib
from django.core.mail.backends.smtp import EmailBackend


class InsecureEmailBackend(EmailBackend):
    """
    Backend SMTP que DESACTIVA la verificación del certificado SSL.
    ÚSALO SOLO EN DESARROLLO.
    """

    def _get_ssl_context(self):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx

    def open(self):
        if self.connection:
            return False

        try:
            if self.use_ssl:
                self.connection = smtplib.SMTP_SSL(
                    self.host,
                    self.port,
                    timeout=self.timeout,
                    context=self._get_ssl_context(),
                )
            else:
                self.connection = smtplib.SMTP(
                    self.host,
                    self.port,
                    timeout=self.timeout,
                )

            if self.use_tls:
                self.connection.starttls(context=self._get_ssl_context())

            if self.username and self.password:
                self.connection.login(self.username, self.password)

            return True
        except OSError:
            if not self.fail_silently:
                raise
            return False
