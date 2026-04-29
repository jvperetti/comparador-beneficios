🛡️ Auditoria Inteligente de Benefícios (TRI x Sênior)

Um sistema completo de conciliação de dados desenvolvido para automatizar, auditar e validar faturas de vale-transporte corporativo. O sistema cruza os relatórios gerados pelo sistema de folha de pagamento (Sênior) com os extratos da operadora de transporte (TRI), identificando divergências, sobras e faltas de maneira inteligente.

🎯 O Problema Resolvido

Processos manuais de auditoria de benefícios são lentos e propensos a falhas. Os PDFs gerados pelos sistemas corporativos frequentemente vêm com "dados sujos", formatações quebradas, e os nomes dos benefícios concatenados aos nomes dos colaboradores (ex: VALQUIRIA RIBEIRO DOS SA N T O S TRI LINHA UNICAONIBUS).

Esta aplicação resolve esse gargalo extraindo o texto bruto, aplicando expressões regulares complexas para higienização dos dados e cruzando os valores através de Fuzzy Matching (similaridade de strings), entregando um relatório limpo e priorizado em segundos.

✨ Funcionalidades em Destaque

Motor de Extração de PDF: Leitura automatizada de tabelas e textos contínuos utilizando pdfplumber.

Higienização Avançada (Regex): Lógica customizada ("Guilhotina de Regex") para limpar caracteres fantasmas e remover nomes de benefícios grudados aos nomes dos colaboradores.

Cruzamento Inteligente (Fuzzy Matching): Algoritmo que perdoa erros de digitação, abreviações ou espaços anormais, comparando a similaridade das strings (SequenceMatcher) para garantir um match preciso entre os dois sistemas.

Interface Híbrida (Eel): Front-end robusto utilizando tecnologias Web (HTML/JS/CSS) conectado diretamente a um Back-end em Python.

Exportação Priorizada: Geração automática de relatórios .xlsx (Excel), ordenando os dados por nível de criticidade (1º Faltas/Sobras, 2º Divergências de Valores, 3º Conciliados).

UI/UX: Design corporativo em Dark Mode, utilizando Glassmorphism, Bootstrap 5 e animações renderizadas em Canvas nativo.

🚀 Tecnologias Utilizadas

Back-end: Python, Pandas, Regex (re), difflib (SequenceMatcher), pdfplumber.

Front-end: HTML5, CSS3, JavaScript, Bootstrap 5, FontAwesome.

Ponte & Empacotamento: Eel (Desktop Web-App) e PyInstaller (Geração de .exe).

⚙️ Como rodar o projeto localmente
1. Clone o repositório

Bash
git clone https://github.com/jvperetti/comparador-beneficios.git
cd comparador-beneficios
2. Crie e ative um ambiente virtual (Opcional, mas recomendado)

Bash
python -m venv venv
# No Windows:
venv\Scripts\activate
# No Linux/Mac:
source venv/bin/activate
3. Instale as dependências

Bash
pip install eel pandas pdfplumber openpyxl
4. Execute a aplicação

Bash
python main.py
A interface do sistema abrirá automaticamente como um software de janela nativa.
