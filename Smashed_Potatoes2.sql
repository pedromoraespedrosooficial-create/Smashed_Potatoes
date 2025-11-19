CREATE DATABASE Smashed_Potatoes2;
-- Garante que você está usando o banco de dados correto
USE Smashed_Potatoes2;
GO

-- Adiciona a nova coluna que vai ligar uma resposta ao seu comentário "pai"
ALTER TABLE Comentarios
ADD parent_id INT NULL;
GO

-- (Opcional, mas recomendado) Cria a chave estrangeira (relação)
ALTER TABLE Comentarios
ADD CONSTRAINT FK_Comentarios_Parent
FOREIGN KEY (parent_id)
REFERENCES Comentarios(id_comentario);
GO

-- Seleciona todos os usuários cadastrados
SELECT * FROM Usuarios;

-- Seleciona todos os filmes cadastrados
SELECT * FROM Filmes;

-- Seleciona todas as séries cadastradas
SELECT * FROM Series;

-- Seleciona todos os comentários feitos
SELECT * FROM Comentarios;

-- Seleciona todas as avaliações (notas) dadas
SELECT * FROM Avaliacoes;

-- 1. A tabela NOVA que criei: Favoritos
--    Isso mostrará quem favoritou o quê.
PRINT '--- Conteúdo da nova tabela: Favoritos ---';
SELECT 
    id_favorito, 
    id_usuario, 
    tipo, 
    id_referencia, 
    data_favoritado 
FROM 
    Favoritos;
GO


-- 2. A tabela que ALTEREI: Comentarios
--    Este select foca na nova coluna parent_id.
PRINT '--- Conteúdo da tabela alterada: Comentarios (ver nova coluna parent_id) ---';
SELECT 
    id_comentario, 
    parent_id,  -- A nova coluna!
    comentario, 
    id_usuario, 
    data_comentario 
FROM 
    Comentarios
ORDER BY
    data_comentario DESC; -- Mostra os mais novos primeiro
GO

USE Smashed_Potatoes2;
GO

USE Smashed_Potatoes2;
GO
USE Smashed_Potatoes2;
GO

-- Adiciona a nova coluna na tabela de solicitações
ALTER TABLE PasswordResetRequests
ADD generated_temp_password VARCHAR(100) NULL;
GO

PRINT 'Coluna generated_temp_password adicionada com sucesso!';

USE Smashed_Potatoes2;
GO

PRINT '--- INICIANDO SCRIPT DE CORREÇÃO MESTRE ---';

-- 1. LIMPEZA: Garantir que nenhuma "flag" antiga exista em Usuarios
PRINT '... 1. Limpando tabela Usuarios...';

-- Remove a "flag" da Solução 1 (se ela ainda existir por algum motivo)
IF EXISTS (SELECT * FROM sys.columns WHERE object_id = OBJECT_ID('Usuarios') AND name = 'senha_reset_request')
BEGIN
    PRINT '--> Deletando coluna antiga [senha_reset_request]...';
    DECLARE @constraint_name NVARCHAR(200);
    SELECT @constraint_name = obj.name
    FROM sys.objects obj
    JOIN sys.columns col ON obj.object_id = col.default_object_id
    WHERE obj.type = 'D' AND col.object_id = OBJECT_ID('Usuarios') AND col.name = 'senha_reset_request';
    
    IF @constraint_name IS NOT NULL
    BEGIN
        EXEC('ALTER TABLE Usuarios DROP CONSTRAINT ' + @constraint_name);
    END
    ALTER TABLE Usuarios DROP COLUMN senha_reset_request;
END

-- Remove a "flag" da Solução 2 (que você rodou)
IF EXISTS (SELECT * FROM sys.columns WHERE object_id = OBJECT_ID('Usuarios') AND name = 'force_password_reset')
BEGIN
    PRINT '--> Deletando coluna antiga [force_password_reset]...';
    DECLARE @constraint_name_2 NVARCHAR(200);
    SELECT @constraint_name_2 = obj.name
    FROM sys.objects obj
    JOIN sys.columns col ON obj.object_id = col.default_object_id
    WHERE obj.type = 'D' AND col.object_id = OBJECT_ID('Usuarios') AND col.name = 'force_password_reset';
    
    IF @constraint_name_2 IS NOT NULL
    BEGIN
        EXEC('ALTER TABLE Usuarios DROP CONSTRAINT ' + @constraint_name_2);
    END
    ALTER TABLE Usuarios DROP COLUMN force_password_reset;
END

PRINT '--> Tabela Usuarios limpa.';
GO

-- 2. CRIAÇÃO: Criar a tabela de "Tickets" (Solução 3, a que queremos)
PRINT '... 2. Criando tabela [PasswordResetRequests]...';
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[PasswordResetRequests]') AND type in (N'U'))
BEGIN
    PRINT '--> Tabela não encontrada. Criando agora...';
    CREATE TABLE PasswordResetRequests (
        id_request INT PRIMARY KEY IDENTITY(1,1),
        id_usuario INT NOT NULL,
        username VARCHAR(80) NOT NULL,
        justification_text VARCHAR(500) NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'pendente',
        data_solicitacao DATETIME NOT NULL DEFAULT GETDATE(),
        -- Adiciona a coluna da senha temporária IMEDIATAMENTE
        generated_temp_password VARCHAR(100) NULL, 
        
        CONSTRAINT FK_ResetRequests_Usuario FOREIGN KEY (id_usuario) REFERENCES Usuarios(id_usuario)
    );
    PRINT '--> Tabela [PasswordResetRequests] criada com sucesso.';
END
ELSE
BEGIN
    PRINT '--> Tabela [PasswordResetRequests] já existe. Verificando colunas...';
    -- Se a tabela já existe (de alguma forma), apenas garante que a coluna da senha está lá
    IF NOT EXISTS (SELECT * FROM sys.columns WHERE object_id = OBJECT_ID('PasswordResetRequests') AND name = 'generated_temp_password')
    BEGIN
        PRINT '--> Adicionando coluna [generated_temp_password]...';
        ALTER TABLE PasswordResetRequests
        ADD generated_temp_password VARCHAR(100) NULL;
        PRINT '--> Coluna [generated_temp_password] adicionada.';
    END
    ELSE
    BEGIN
        PRINT '--> Coluna [generated_temp_password] já existe. Perfeito.';
    END
END
GO

PRINT '--- CORREÇÃO MESTRE CONCLUÍDA ---';
PRINT 'Seu banco de dados agora está 100% sincronizado com a solução de "Ticket de Aprovação".';



USE Smashed_Potatoes2;
GO

-- Cria a nova tabela para a "fila de recomendações"
CREATE TABLE Recomendacoes (
    id_recomendacao INT PRIMARY KEY IDENTITY(1,1),
    id_usuario INT NOT NULL,
    titulo_sugerido VARCHAR(200) NOT NULL,
    tipo VARCHAR(10) NOT NULL, -- 'filme' ou 'serie'
    justificativa_texto VARCHAR(500) NULL, -- Opcional
    status VARCHAR(20) NOT NULL DEFAULT 'pendente', -- 'pendente', 'adicionado', 'rejeitado'
    data_solicitacao DATETIME NOT NULL DEFAULT GETDATE(),
    
    CONSTRAINT FK_Recomendacoes_Usuario FOREIGN KEY (id_usuario) REFERENCES Usuarios(id_usuario)
);
GO

PRINT 'Tabela "Recomendacoes" criada com sucesso!';




-- Garante que estamos usando o banco de dados correto
USE Smashed_Potatoes2;
GO

PRINT '--- 🎬 Adicionando 12 novos Filmes... ---';
GO

-- Insere 12 filmes populares que não estão na sua lista
INSERT INTO Filmes 
    (nome, descricao, categoria, bilheteria, url_trailer, url_recomendacao, url_poster)
VALUES 
(
    N'Um Sonho de Liberdade',
    N'Dois homens presos criam um laço de amizade ao longo de vários anos, encontrando consolo e eventual redenção através de atos de decência comum.',
    N'Drama',
    73300000.00,
    N'https://www.youtube.com/watch?v=QsXllXo99Ys',
    N'https://www.youtube.com/watch?v=Y9YfOJo46Ik',
    N'https://http2.mlstatic.com/D_NQ_NP_2X_802820-MLB27201103698_042018-F.webp'
),
(
    N'O Cavaleiro das Trevas',
    N'Quando a ameaça conhecida como Coringa emerge de seu passado misterioso, ele causa estragos e caos no povo de Gotham. Batman deve aceitar um dos maiores testes psicológicos e físicos de sua vida.',
    N'Ação/Super-herói',
    1006234167.00,
    N'https://www.youtube.com/watch?v=_8Hjj7Ka7VE',
    N'https://www.youtube.com/watch?v=dfsLhIdOQ3c',
    N'https://upload.wikimedia.org/wikipedia/pt/b/b7/TheDarkKnightRises.jpg'
),
(
    N'A Origem',
    N'Um ladrão que rouba segredos corporativos através do uso da tecnologia de compartilhamento de sonhos recebe a tarefa inversa de plantar uma ideia na mente de um C.E.O.',
    N'Ficção Científica/Ação',
    829895144.00,
    N'https://www.youtube.com/watch?v=R_VX0e0PX90',
    N'https://www.youtube.com/watch?v=Y9gZPtuYfy4',
    N'https://upload.wikimedia.org/wikipedia/pt/8/84/AOrigemPoster.jpg'
),
(
    N'Pulp Fiction: Tempo de Violência',
    N'As vidas de dois assassinos de aluguel, um boxeador, a esposa de um gângster e um casal de bandidos se entrelaçam em quatro contos de violência e redenção.',
    N'Crime/Drama',
    213928762.00,
    N'https://www.youtube.com/watch?v=nOdKx-Zqx4Q',
    N'https://www.youtube.com/watch?v=EcEHqYXQ0Gg',
    N'https://br.web.img2.acsta.net/r_1920_1080/medias/nmedia/18/36/02/62/18678047.jpg'
),
(
    N'Forrest Gump: O Contador de Histórias',
    N'As presidências de Kennedy e Johnson, o Vietnã, o Watergate e outros eventos históricos se desenrolam pelos olhos de um homem do Alabama com um QI de 75.',
    N'Drama/Comédia',
    678226133.00,
    N'https://www.youtube.com/watch?v=vDY_uZAaU7g',
    N'https://www.youtube.com/watch?v=wNhTCXxE5Ww',
    N'https://media.filmelier.com/images/filmes/cartaz/ByNSwHwfZ_ForrestGump_Filmmelier_Poster.png'
),
(
    N'Matrix',
    N'Um hacker de computador aprende com misteriosos rebeldes sobre a verdadeira natureza de sua realidade e seu papel na guerra contra seus controladores.',
    N'Ficção Científica/Ação',
    467222728.00,
    N'https://www.youtube.com/watch?v=2KnZac176Hs',
    N'https://www.youtube.com/watch?v=bZ9GwQDsznI',
    N'https://ingresso-a.akamaihd.net/prd/img/movie/matrix/12aa381c-42ca-495c-a807-fb13e2016c8c.webp'
),
(
    N'O Poderoso Chefão',
    N'O patriarca de uma dinastia do crime organizado transfere o controle de seu império clandestino para seu relutante filho.',
    N'Drama/Crime',
    246120974.00,
    N'https://www.youtube.com/watch?v=SaHZHU-44XA',
    N'https://www.youtube.com/watch?v=fzaOxMcrA2A',
    N'https://ingresso-a.akamaihd.net/prd/img/movie/o-poderoso-chefao-50-anos/008274f7-a76d-484f-8b5b-1c639c2ce46b.jpg'
),
(
    N'O Senhor dos Anéis: O Retorno do Rei',
    N'Gandalf e Aragorn lideram o Mundo dos Homens contra o exército de Sauron para desviar seu olhar de Frodo e Sam enquanto eles se aproximam da Montanha da Perdição com o Um Anel.',
    N'Fantasia/Aventura',
    1146436214.00,
    N'https://www.youtube.com/watch?v=LiKeQrChkTY',
    N'https://www.youtube.com/watch?v=35Y0ZyqJQvg',
    N'https://upload.wikimedia.org/wikipedia/pt/0/0d/EsdlaIII.jpg'
),
(
    N'Clube da Luta',
    N'Um funcionário de escritório sem sono e um fabricante de sabão formam um clube de luta clandestino que evolui para algo muito, muito maior.',
    N'Drama/Suspense',
    101209702.00,
    N'https://www.youtube.com/watch?v=eBKvlCf0B4g',
    N'https://www.youtube.com/watch?v=JFF8DTz21UY',
    N'https://upload.wikimedia.org/wikipedia/pt/2/2b/FightClubPoster.jpg'
),
(
    N'Interestelar',
    N'Uma equipe de exploradores viaja através de um buraco de minhoca no espaço na tentativa de garantir a sobrevivência da humanidade.',
    N'Ficção Científica/Drama',
    701729206.00,
    N'https://www.youtube.com/watch?v=UpGFBQOrZmQ',
    N'https://www.youtube.com/watch?v=5HKcmF1VQl8',
    N'https://upload.wikimedia.org/wikipedia/pt/3/3a/Interstellar_Filme.png'
),
(
    N'A Viagem de Chihiro',
    N'Durante a mudança de sua família para o subúrbio, uma menina de 10 anos vagueia por um mundo governado por deuses, bruxas e espíritos, e onde os humanos são transformados em bestas.',
    N'Animação/Fantasia',
    395800000.00,
    N'https://www.youtube.com/watch?v=SgZI655GgHk',
    N'https://www.youtube.com/watch?v=Rrf2nLzFToo',
    N'https://upload.wikimedia.org/wikipedia/pt/3/3b/A_Viagem_de_Chihiro.JPG'
),
(
    N'Gladiador',
    N'Um general romano traído é forçado a se tornar um gladiador. Sua popularidade cresce, e ele desafia o imperador que o traiu.',
    N'Ação/Drama',
    460500000.00,
    N'https://www.youtube.com/watch?v=P5ieIbInFpg',
    N'https://www.youtube.com/watch?v=ugRZ0EtkDC0',
    N'https://upload.wikimedia.org/wikipedia/pt/4/44/GladiadorPoster.jpg'
);
GO

PRINT '--- 📺 Adicionando 12 novas Séries... ---';
GO

-- Insere 12 séries populares que não estão na sua lista
INSERT INTO Series
    (nome, descricao, categoria, streaming, url_trailer, url_recomendacao, url_poster)
VALUES
(
    N'Game of Thrones',
    N'Nove famílias nobres lutam pelo controle das terras míticas de Westeros, enquanto um antigo inimigo retorna após estar adormecido por milênios.',
    N'Fantasia/Drama',
    N'Max',
    N'https://www.youtube.com/watch?v=KPLWWIOCOOQ',
    N'https://www.youtube.com/watch?v=LMFRKZOtsjk',
    N'https://upload.wikimedia.org/wikipedia/pt/a/a4/Game_of_Thrones_Temporada_1_Poster.jpg'
),
(
    N'Friends',
    N'Segue a vida pessoal e profissional de seis amigos de 20 e poucos anos vivendo em Manhattan.',
    N'Comédia/Sitcom',
    N'Max',
    N'http://youtube.com/watch?v=6vGqBfxM5UA',
    N'https://www.youtube.com/watch?v=5TmXLmZv-qM',
    N'https://cinema10.com.br/upload/filmes/filmes_15386_65as0da.jpg?default=poster'
),
(
    N'The Office',
    N'Um mocumentário sobre um grupo de funcionários de escritório típicos, onde o dia de trabalho consiste em conflitos de ego, comportamento inadequado e tédio.',
    N'Comédia/Mockumentary',
    N'Netflix/Max',
    N'https://www.youtube.com/watch?v=ZyqXtLL5Q6I',
    N'https://www.youtube.com/watch?v=oB6vvJTyiLM',
    N'https://ipfibra.com.br/site/wp-content/uploads/2022/10/MV5BMDNkOTE4NDQtMTNmYi00MWE0LWE4ZTktYTc0NzhhNWIzNzJiXkEyXkFqcGdeQXVyMzQ2MDI5NjU@._V1_.jpg'
),
(
    N'Peaky Blinders: Sangue, Apostas e Navalhas',
    N'Uma família de gângsteres baseada em Birmingham, Inglaterra, em 1919, logo após a Primeira Guerra Mundial.',
    N'Drama/Crime',
    N'Netflix',
    N'https://www.youtube.com/watch?v=ZeqcBTHGVYo',
    N'https://www.youtube.com/watch?v=StkCTIn-_5U',
    N'https://nomoremag.com/wp-content/uploads/2020/09/Peaky-Blinders.jpg'
),
(
    N'Black Mirror',
    N'Uma antologia de ficção científica que explora um futuro distorcido e de alta tecnologia, onde as maiores inovações da humanidade colidem com seus instintos mais sombrios.',
    N'Ficção Científica/Suspense',
    N'Netflix',
    N'https://www.youtube.com/watch?v=W210J2A49TA',
    N'https://www.youtube.com/watch?v=ThnXr5rAldM',
    N'https://m.media-amazon.com/images/I/81UcD17TMrL._SY522_.jpg'
),
(
    N'Sherlock',
    N'Uma versão moderna das histórias de Sir Arthur Conan Doyle, apresentando o excêntrico detetive resolvendo crimes na Londres do século 21.',
    N'Mistério/Drama',
    N'N/A',
    N'https://www.youtube.com/watch?v=Eq3pF5OhlJk',
    N'https://www.youtube.com/watch?v=tHBulk8F5Mw',
    N'https://m.media-amazon.com/images/I/411rgJb3YiL._SY445_SX342_ML2_.jpg'
),
(
    N'Os Sopranos',
    N'O chefe da máfia de Nova Jersey, Tony Soprano, lida com problemas pessoais e profissionais que afetam seu estado mental, levando-o a procurar ajuda psiquiátrica.',
    N'Drama/Crime',
    N'Max',
    N'https://www.youtube.com/watch?v=RLxds3asX54',
    N'https://www.youtube.com/watch?v=PKouWeUst20',
    N'https://m.media-amazon.com/images/I/81J2BU6jPgL._AC_SY300_SX300_QL70_ML2_.jpg'
),
(
    N'A Escuta (The Wire)',
    N'Uma visão realista da vida urbana em Baltimore, contada do ponto de vista de traficantes e policiais.',
    N'Drama/Crime',
    N'Max',
    N'https://www.youtube.com/watch?v=1S5khOZ1wBs',
    N'https://www.youtube.com/watch?v=JOyV1EUuz-E',
    N'https://images.justwatch.com/poster/312371111/s166/temporada-4.avif'
),
(
    N'Better Call Saul',
    N'A história de como o advogado de moral duvidosa Jimmy McGill se transforma em Saul Goodman, o advogado criminalista de Breaking Bad.',
    N'Drama/Crime',
    N'Netflix',
    N'https://www.youtube.com/watch?v=FAdiEjeNRi0',
    N'https://www.youtube.com/watch?v=9IfEFGIUB7Q',
    N'https://m.media-amazon.com/images/I/81gwy45Dx7L._AC_SY879_.jpg'
),
(
    N'A Casa do Dragão',
    N'A história da Casa Targaryen, ambientada 200 anos antes dos eventos de "Game of Thrones".',
    N'Fantasia/Drama',
    N'Max',
    N'https://www.youtube.com/watch?v=i4bHdYT5D40',
    N'https://www.youtube.com/watch?v=8at2120pnEQ',
    N'https://wp.ufpel.edu.br/empauta/files/2022/09/Imagem-1-2.jpeg'
),
(
    N'The Boys',
    N'Um grupo de vigilantes decide enfrentar super-heróis corruptos que abusam de seus superpoderes.',
    N'Ação/Comédia',
    N'Prime Video',
    N'https://www.youtube.com/watch?v=43YeHlEOUCw',
    N'https://www.youtube.com/watch?v=4eqG4ZprKek',
    N'https://s2.glbimg.com/e-Onx3L8q79OktYj3sUx4WrRIDM=/e.glbimg.com/og/ed/f/original/2020/08/04/butcher-_clean.jpg'
),
(
    N'Arcane',
    N'Ambientada no universo de League of Legends, a série mergulha no delicado equilíbrio entre as cidades ricas de Piltover e o submundo de Zaun.',
    N'Animação/Ação',
    N'Netflix',
    N'https://www.youtube.com/watch?v=3MB3OK3Xnvs',
    N'https://www.youtube.com/watch?v=bJnBSyTKp-Q',
    N'https://p2.trrsf.com/image/fget/cf/1548/0/images.terra.com/2024/11/19/1663126913-20241119-arcane-1.jpg'
);
GO

PRINT '--- ✅ Concluído! 24 novos títulos (12 de cada) adicionados ao banco de dados. ---';
GO

USE Smashed_Potatoes2;
GO

-- Altera o tipo da coluna 'nota' de INT para NUMERIC(4, 1)
-- NUMERIC(4, 1) permite 4 dígitos no total, com 1 casa decimal (ex: 100.0 ou 95.8)
PRINT 'Alterando a coluna [nota] na tabela [Avaliacoes]...';
ALTER TABLE Avaliacoes
ALTER COLUMN nota NUMERIC(4, 1) NOT NULL;
GO

PRINT 'Coluna [nota] atualizada com sucesso para NUMERIC(4, 1)!';