# 🏥 Sistema de Atendimento ao Cliente - Clínica

Um sistema web para gerenciar agendamentos e atendimentos em clínicas de saúde, desenvolvido com Flask.

## ✨ Funcionalidades

- 👤 **Autenticação de Usuários**: Login seguro com hash de senhas
- 📅 **Agendamento**: Sistema de agendamentos com horários disponíveis
- 🏥 **Serviços**: Múltiplos serviços oferecidos:
  - Fisioterapia
  - Pilates
  - Nutrição
  - Acupuntura
  - Avaliação Física
  - Cinesioterapia
  - Fisioterapia Pélvica
  - Podoposturologia
- 📊 **Painel de Controle**: Dashboard para gerenciamento
- 💾 **Banco de Dados**: SQLite para armazenamento seguro

## 🛠️ Instalação

### Pré-requisitos
- Python 3.7+
- pip (gerenciador de pacotes Python)

### Passos

1. **Clone o repositório**
```bash
git clone https://github.com/Vitinhokkk/atendimento-ao-cliente-clinica.git
cd atendimento-ao-cliente-clinica
```

2. **Crie um ambiente virtual**
```bash
python -m venv venv
source venv/bin/activate  # No Windows: venv\Scripts\activate
```

3. **Instale as dependências**
```bash
pip install -r requirements.txt
```

4. **Execute a aplicação**
```bash
python app.py
```

5. **Acesse no navegador**
```
http://localhost:5000
```

## 📋 Requisitos

As dependências do projeto estão listadas em `requirements.txt`:
- Flask
- Werkzeug (para segurança)

## 📁 Estrutura do Projeto

```
.
├── app.py              # Aplicação principal Flask
├── clinica.db          # Banco de dados SQLite
├── requirements.txt    # Dependências Python
├── static/             # Arquivos estáticos (CSS, JS, imagens)
└── templates/          # Templates HTML
```

## 🔒 Segurança

- Senhas são hash-ificadas usando `werkzeug.security`
- Sessões são gerenciadas com Flask sessions
- Variável de ambiente `FLASK_SECRET_KEY` para chave secreta (padrão: "advance-dev-secret")

## 📝 Variáveis de Ambiente

Crie um arquivo `.env` na raiz do projeto (opcional):
```
FLASK_SECRET_KEY=sua-chave-secreta-aqui
```

## 🤝 Contribuindo

1. Faça um fork do projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo LICENSE para mais detalhes.

## 👨‍💻 Autor

**Vitor** - [GitHub](https://github.com/Vitinhokkk)

---

💬 **Dúvidas ou Sugestões?** Abra uma issue no repositório!
