# Calculadora de rescisão

Programa simples para estimar valores devidos em uma demissão sem justa causa.

## Como usar

É necessário ter Python 3.9 ou superior. Não precisa instalar bibliotecas extras.

Para responder às perguntas no terminal:

```powershell
python .\calculadora_rescisao.py
```

Também dá para informar os dados direto no comando:

```powershell
python .\calculadora_rescisao.py --salario 3000 --admissao 01/01/2024 --demissao 15/06/2026 --dias-mes 15 --fgts 10000 --aviso indenizado --ferias-proporcionais 6
```

O cálculo mostra saldo de salário, 13º proporcional, férias, aviso prévio e multa de 40% do FGTS. O resultado é uma estimativa e não inclui descontos de INSS ou Imposto de Renda.
