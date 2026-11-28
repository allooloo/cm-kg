# cmkg-sweep:fix02-kr - ALLOOLOO-FIX-02 (2026-11-28): one layer on the image cmkg-kr-rail runs (FIX-01); extra lines fold by venue and symbol (fold_listings), one record per company where KIND repeats it (load_nodes).
FROM allooloocmkg.azurecr.io/cmkg-sweep@sha256:eedd368fb1103328be97df0f7d3c7b20170139430457e1511ea97c2d18348b95
RUN echo "f3b73b54c6baf1cd30103bccbd56d2d4  /job/ALLOOLOO/CM-KG/RAILS/door/load_nodes.py" | md5sum -c -
RUN echo "b8476c3b379dd4d18780fc657fbf97d7  /job/ALLOOLOO/CM-KG/RAILS/door/fold_listings.py" | md5sum -c -
COPY CM-KG /job/ALLOOLOO/CM-KG
RUN cd /job/ALLOOLOO/CM-KG/RAILS/door && python3 -m py_compile load_nodes.py fold_listings.py
