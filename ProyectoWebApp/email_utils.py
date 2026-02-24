from django.core.mail import EmailMessage

def enviar_reporte_pdf_por_correo(*, subject: str, body: str, to_emails: list[str], pdf_bytes: bytes, filename: str):
    email = EmailMessage(
        subject=subject,
        body=body,
        to=to_emails,
    )
    email.attach(filename, pdf_bytes, "application/pdf")
    email.send(fail_silently=False)
