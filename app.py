import streamlit as st
import pandas as pd
import smtplib
import json
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

# Configuração da página deve ser a primeira chamada Streamlit
st.set_page_config(page_title="Aplicação de Envio de E-mails em Massa", layout="wide")

# ==============================================================================
# ARMAZENAMENTO: usa st.session_state para templates e histórico (sem disco)
# No Streamlit Cloud não há sistema de arquivos persistente entre sessões.
# Credenciais vêm de st.secrets (configure no painel do Streamlit Cloud).
# ==============================================================================

# Inicializar session_state
if "templates" not in st.session_state:
    st.session_state.templates = {}

if "history" not in st.session_state:
    st.session_state.history = []

# Carregar credenciais do st.secrets (com fallback para campos vazios)
def load_credentials():
    try:
        return {
            "smtp_server":   st.secrets.get("smtp_server", ""),
            "smtp_port":     int(st.secrets.get("smtp_port", 587)),
            "smtp_user":     st.secrets.get("smtp_user", ""),
            "smtp_password": st.secrets.get("smtp_password", ""),
            "sender_email":  st.secrets.get("sender_email", ""),
        }
    except Exception:
        return {
            "smtp_server": "",
            "smtp_port": 587,
            "smtp_user": "",
            "smtp_password": "",
            "sender_email": "",
        }

# Enviar e-mail
def send_email(sender, recipients, message, smtp_server, smtp_port, smtp_user, smtp_password):
    try:
        subject = "Acesso Criado"

        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = sender
        msg['To'] = ", ".join(recipients)

        part = MIMEText(message, 'html')
        msg.attach(part)

        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(smtp_user, smtp_password)
        server.sendmail(sender, recipients, msg.as_string())
        server.quit()

        return True, "E-mail enviado com sucesso!"
    except Exception as e:
        return False, f"Erro ao enviar e-mail: {str(e)}"


def main():
    st.title("Aplicação de Envio de E-mails em Massa")

    credentials = load_credentials()
    smtp_configured = all([
        credentials.get("smtp_server"),
        credentials.get("smtp_user"),
        credentials.get("smtp_password"),
    ])

    # ── Barra lateral ──────────────────────────────────────────────────────────
    with st.sidebar:
        st.header("Configurações")
        sidebar_tab1, sidebar_tab2, sidebar_tab3 = st.tabs(["Credenciais", "Respostas Padrão", "Ajuda"])

        # ── Aba Credenciais ────────────────────────────────────────────────────
        with sidebar_tab1:
            st.subheader("Credenciais SMTP")

            if smtp_configured:
                st.success("✅ Credenciais configuradas via Streamlit Secrets.")
                st.markdown(f"**Servidor:** `{credentials['smtp_server']}`")
                st.markdown(f"**Porta:** `{credentials['smtp_port']}`")
                st.markdown(f"**Remetente:** `{credentials['sender_email']}`")
            else:
                st.warning("⚠️ Credenciais não encontradas.")
                st.markdown("""
As credenciais são configuradas no painel do **Streamlit Cloud**, não no código.

**Como configurar:**
1. Acesse seu app em [share.streamlit.io](https://share.streamlit.io)
2. Vá em **Settings → Secrets**
3. Cole o bloco abaixo com seus dados:

```toml
smtp_server   = "email-smtp.us-east-1.amazonaws.com"
smtp_port     = 587
smtp_user     = "SEU_USUARIO_SMTP"
smtp_password = "SUA_SENHA_SMTP"
sender_email  = "seu@email.com"
```
""")

        # ── Aba Respostas Padrão ───────────────────────────────────────────────
        with sidebar_tab2:
            st.subheader("Gerenciar Respostas Padrão")
            st.info("ℹ️ Os templates ficam salvos apenas durante a sessão atual.")

            with st.form("new_template_form"):
                template_name    = st.text_input("Nome", placeholder="Ex: Boas-vindas")
                template_content = st.text_area("Conteúdo HTML", height=250,
                                                placeholder="<p>Olá,</p><p>Seu conteúdo aqui...</p>")
                if st.form_submit_button("Salvar Resposta Padrão"):
                    if template_name and template_content:
                        st.session_state.templates[template_name] = template_content
                        st.success(f"Template '{template_name}' salvo!")
                    else:
                        st.error("Preencha o nome e o conteúdo.")

            if st.session_state.templates:
                st.subheader("Templates Existentes")
                template_to_view = st.selectbox("Selecione para visualizar",
                                                options=list(st.session_state.templates.keys()))
                if template_to_view:
                    st.text_area("Conteúdo", value=st.session_state.templates[template_to_view],
                                 height=180, disabled=True)
                    if st.button("🗑️ Excluir Template"):
                        del st.session_state.templates[template_to_view]
                        st.success(f"Template '{template_to_view}' excluído!")
                        st.rerun()

        # ── Aba Ajuda ──────────────────────────────────────────────────────────
        with sidebar_tab3:
            st.subheader("Ajuda")
            st.markdown("""
### Como usar
1. Configure os **Secrets** no painel do Streamlit Cloud
2. Crie respostas padrão na aba "Respostas Padrão"
3. Na tela principal, selecione um template e adicione destinatários
4. Personalize a mensagem se necessário
5. Clique em **Enviar E-mails**

### Tags HTML úteis
- `<p>Parágrafo</p>`
- `<b>Negrito</b>` / `<i>Itálico</i>`
- `<a href="https://...">Link</a>`
- `<br>` para quebra de linha

### Observações sobre a nuvem
- Os templates são resetados ao fechar/recarregar o app.
- Para templates permanentes, salve o conteúdo HTML em um arquivo
  no repositório e carregue-o no código.
- O histórico de envios também fica apenas na sessão atual.
""")

    # ── Conteúdo principal ─────────────────────────────────────────────────────
    tab1, tab2 = st.tabs(["Enviar E-mails", "Histórico de Envios"])

    with tab1:
        if not smtp_configured:
            st.warning("⚠️ Configure suas credenciais SMTP nos Secrets do Streamlit Cloud antes de enviar.")

        st.subheader("Compor E-mail")

        template_options = ["Selecione uma resposta padrão..."] + list(st.session_state.templates.keys())
        selected_template = st.selectbox("Resposta Padrão", options=template_options)

        st.info("**Assunto fixo:** Acesso Criado")

        email_recipients = st.text_area("Destinatários (um por linha)",
                                        placeholder="usuario1@exemplo.com\nusuario2@exemplo.com")

        default_content = (
            st.session_state.templates[selected_template]
            if selected_template != "Selecione uma resposta padrão..."
            else "<p>Olá,</p>\n\n<p>Digite sua mensagem aqui.</p>\n\n<p>Atenciosamente,</p>"
        )

        email_content = st.text_area("Conteúdo do E-mail (HTML)", value=default_content, height=300)

        if st.checkbox("👁️ Visualizar E-mail"):
            st.subheader("Pré-visualização")
            st.markdown("**Assunto:** Acesso Criado")
            st.markdown(email_content, unsafe_allow_html=True)

        if st.button("📤 Enviar E-mails", type="primary"):
            if not smtp_configured:
                st.error("Configure as credenciais SMTP primeiro.")
            elif not email_recipients.strip():
                st.error("Adicione pelo menos um destinatário.")
            elif not email_content.strip():
                st.error("O conteúdo do e-mail está vazio.")
            else:
                recipients_list = [e.strip() for e in email_recipients.splitlines() if e.strip()]

                with st.spinner(f"Enviando para {len(recipients_list)} destinatário(s)..."):
                    success, message = send_email(
                        sender=credentials["sender_email"],
                        recipients=recipients_list,
                        message=email_content,
                        smtp_server=credentials["smtp_server"],
                        smtp_port=credentials["smtp_port"],
                        smtp_user=credentials["smtp_user"],
                        smtp_password=credentials["smtp_password"],
                    )

                if success:
                    st.success(message)
                    st.session_state.history.append({
                        "Data/Hora":     datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "Assunto":       "Acesso Criado",
                        "Destinatários": len(recipients_list),
                        "Status":        "✅ Sucesso",
                    })
                else:
                    st.error(message)
                    st.session_state.history.append({
                        "Data/Hora":     datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "Assunto":       "Acesso Criado",
                        "Destinatários": len(recipients_list),
                        "Status":        f"❌ Erro: {message}",
                    })

    with tab2:
        st.subheader("Histórico de Envios")
        if st.session_state.history:
            df = pd.DataFrame(st.session_state.history)
            st.dataframe(df, use_container_width=True)

            csv = df.to_csv(index=False).encode("utf-8")
            st.download_button("⬇️ Baixar histórico CSV", data=csv,
                               file_name="historico_envios.csv", mime="text/csv")
        else:
            st.info("Nenhum envio registrado nesta sessão.")


if __name__ == "__main__":
    main()
