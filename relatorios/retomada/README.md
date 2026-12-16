# Retomadas priorizadas e desempenho por responsabilidade

Lê o `dados/atual.json` do monitoramento diário (`spx-os/clientes/tozi-docs/monitoramento/`) e gera:

- painel HTML autocontido: fila de retomada ordenada, e desempenho por responsabilidade com **IA** e **equipe** em colunas separadas;
- PDF do mesmo painel (Chromium sem janela).

```powershell
python -X utf8 retomada.py <atual.json> <saida.html>
node gerar_pdf.js <saida.html> <saida.pdf>   # precisa do playwright (PLAYWRIGHT_DIR aponta para o node_modules)
python -X utf8 -m unittest tests.test_retomada -v   # na raiz do repositório
```

Entrada e saída ficam **fora** do repositório (ele é público; as conversas têm dado de cliente). Os testes usam dados sintéticos.

Critério da fila (sem ler texto de conversa): frente de maior valor sobe, cliente que voltou sem resposta da equipe sobe mais,
quem a equipe já atendeu desce, quem pediu para não ser contatado sai. Empate: conversa mais recente primeiro.
