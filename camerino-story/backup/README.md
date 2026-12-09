# Backup del database

Dump di Postgres in formato custom (`pg_dump -Fc`). Le immagini a cui il DB fa riferimento sono nel repo, in `backend/data/images`: dopo il ripristino vengono servite così come sono.

Creare un nuovo dump (con docker-compose avviato):

```powershell
docker exec swordy-db-1 pg_dump -U greenathon -d greenathon -Fc -f /tmp/db.dump
docker cp swordy-db-1:/tmp/db.dump backup/greenathon-AAAAMMGG-HHMM.dump
```

Ripristinare (sovrascrive i dati attuali):

```powershell
docker cp backup/greenathon-20261203-0053.dump swordy-db-1:/tmp/db.dump
docker exec swordy-db-1 pg_restore -U greenathon -d greenathon --clean --if-exists /tmp/db.dump
```
