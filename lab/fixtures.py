PASSWD = """root:x:0:0:root:/root:/bin/bash
daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin
www-data:x:33:33:www-data:/var/www:/usr/sbin/nologin
lab:x:1000:1000:Usuario ficticio del laboratorio:/home/lab:/bin/bash
"""

BACKUP_SQL = """-- Volcado ficticio del laboratorio SafeIT. Ningun dato es real.
DROP TABLE IF EXISTS `usuarios`;
CREATE TABLE `usuarios` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `correo` varchar(120) NOT NULL,
  `hash` varchar(64) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;
INSERT INTO `usuarios` VALUES (1,'ana@ejemplo.invalid','lab-hash-ficticio-1');
INSERT INTO `usuarios` VALUES (2,'luis@ejemplo.invalid','lab-hash-ficticio-2');
INSERT INTO `usuarios` VALUES (3,'sofia@ejemplo.invalid','lab-hash-ficticio-3');
"""

ENV_FILE = """APP_ENV=production
APP_DEBUG=true
DB_HOST=db.interno.lab
DB_USER=lab_user
DB_PASSWORD=lab-contrasena-ficticia
JWT_SECRET=lab-secreto-ficticio-no-usar
API_KEY=lab-api-key-ficticia
SMTP_PASSWORD=lab-smtp-ficticia
"""

GIT_CONFIG = """[core]
\trepositoryformatversion = 0
\tfilemode = true
\tbare = false
\tlogallrefupdates = true
[remote "origin"]
\turl = https://github.com/lab-ficticio/pedidos-api.git
\tfetch = +refs/heads/*:refs/remotes/origin/*
[branch "main"]
\tremote = origin
\tmerge = refs/heads/main
"""

GIT_HEAD = "ref: refs/heads/main\n"

CROSSDOMAIN = """<?xml version="1.0"?>
<cross-domain-policy>
  <allow-access-from domain="*" />
</cross-domain-policy>
"""

SECURITY_TXT = """Contact: https://safeit.ilyacori.com
Preferred-Languages: es
Comment: Objetivo de laboratorio de SafeIT con fallos deliberados y datos ficticios.
"""

CONTRACTS_CSV = """id,cliente,monto
1,Cliente Ficticio A,1000
2,Cliente Ficticio B,2500
"""
