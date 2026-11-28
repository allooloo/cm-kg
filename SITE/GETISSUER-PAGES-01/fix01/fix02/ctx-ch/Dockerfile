# cmkg-sweep:fix02-ch - ALLOOLOO-FIX-02 (2026-11-28): one layer on the image cmkg-ch-rail runs (FIX-01); extra lines fold by venue and symbol (fold_listings), one record per company where KIND repeats it (load_nodes).
FROM allooloocmkg.azurecr.io/cmkg-sweep@sha256:bdd9a71e933b07ccddf5d64e15dbc620ba0f69c96a1c88ee72a982af1283c78f
RUN echo "f3b73b54c6baf1cd30103bccbd56d2d4  /job/ALLOOLOO/CM-KG/RAILS/door/load_nodes.py" | md5sum -c -
RUN echo "b8476c3b379dd4d18780fc657fbf97d7  /job/ALLOOLOO/CM-KG/RAILS/door/fold_listings.py" | md5sum -c -
COPY CM-KG /job/ALLOOLOO/CM-KG
RUN cd /job/ALLOOLOO/CM-KG/RAILS/door && python3 -m py_compile load_nodes.py fold_listings.py
