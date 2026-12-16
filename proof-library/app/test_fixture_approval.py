"""Synthetic approval for disposable test PDFs only. Never used by application."""
from datetime import date
from dataclasses import replace

def fixture_publish(book,root,c,**kwargs):
    from new_proof_scanner import publish
    if kwargs.get('approval_confirmed'):c=replace(c,approval_date=date.today().isoformat(),approval_reference='TEST FIXTURE — simulated customer approval')
    return publish(book,root,c,**kwargs)
