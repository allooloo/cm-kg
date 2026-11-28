# cmkg-sweep:history-03 - GETISSUER-HISTORY-01 (2026-11-28): one layer on the backfill jobs' image: the history step (RAILS/history) and its JOB_MODE branch in job_node.py.
FROM allooloocmkg.azurecr.io/cmkg-sweep@sha256:6b62e285791e8fd17db58c632139f82883f8bc88fc62cf7f2e0d288d32d28893
RUN echo "468e504c3a8ce299285152993704bf49  /job/ALLOOLOO/CM-KG/RAILS/job/job_node.py" | md5sum -c -
RUN echo "8acd8369d02755294bb6cbba0517820d  /job/ALLOOLOO/CM-KG/RAILS/backfill/backfill.py" | md5sum -c -
COPY ALLOOLOO /job/ALLOOLOO
RUN cd /job/ALLOOLOO/CM-KG/RAILS && /usr/local/bin/python3 -m py_compile job/job_node.py history/history_build.py history/edgar_ex99.py history/history_store.py history/wire_pages.py
