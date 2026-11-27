# Marcos e critérios de aceitação

1. Compilação ARM64: coletar erros do editor, corrigir um grupo por vez (APIs indisponíveis, dependências editor-only, display server). Preservar licença MIT e manter patches em controle de versão. Não tratar biblioteca .a como aplicativo.
2. Inicialização: app host UIKit a partir do template Apple oficial; ajustar argumentos para --project-manager ou --editor --path <pasta gravável>; manter projetos em Documents ou Application Support; validar Info.plist, empacotamento, símbolos e assinatura. Não assumir que o gerenciador funciona sem alterações.
3. Processo único: eliminar dependência do relançamento/processos filhos para abrir projeto e jogar. Investigar integração de runtime em processo único ou aplicativo jogador separado. Validar encerramento e retorno ao editor. Não tentar executar código nativo baixado ou contornar restrições do sistema.
4. Interface: áreas seguras, orientação horizontal, alvos de toque, teclado, mouse, gestos de câmera, painéis recolhíveis. Preservar recursos originais e formato project.godot, tscn, gd.
5. Arquivos: importação via Files/document picker, cópia para sandbox, permissões, backup e round-trip com desktop. Começar por GDScript e GLB. Plugins nativos, C# e exportação local ficam fora do primeiro marco.
6. Testes em iPhone 13 real: abrir/criar projeto, editar nó, salvar, fechar/reabrir, importar GLB, executar cena, parar, repetir 10 vezes; medir FPS, memória e estabilidade; validar projeto Terra Brava em cópia separada, nunca no original.
7. Distribuição: gerar IPA apenas após link e inicialização verificados; assinar com método legítimo compatível com o dispositivo. Sem prometer instalação com certificado genérico.

Estado atual: scripts de build e cena de diagnóstico preparados; build macOS/iOS, assinatura, execução, editor e interface touch não validados.
