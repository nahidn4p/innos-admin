from datetime import datetime
from decimal import Decimal


def convert_objects_to_iso(rows):
    for i, row in enumerate(rows):
        row_as_list = list(row)
        for j, value in enumerate(row_as_list):
            if isinstance(value, datetime):
                row_as_list[j] = value.isoformat()
            elif isinstance(value, Decimal):
                row_as_list[j] = float(value)
        rows[i] = tuple(row_as_list)
    return rows


def query_objects_to_dicts(rows, column_list):
    return [dict(zip(column_list, row)) for row in rows]


Q_PSQL_TOTAL_DB_SIZE = "SELECT pg_size_pretty(pg_database_size(current_database())) AS size_in_mb;"

Q_PSQL_EACH_TABLE_SIZE = """
    select table_name,
    pg_size_pretty(pg_relation_size(quote_ident(table_name))) as table_size,
    pg_relation_size(quote_ident(table_name)) as absolute_size
    from information_schema.tables
    where table_schema = 'public'
    order by 3 desc;
"""

Q_MCART_PURCHASED = """
    SELECT * FROM resumeweb_mcart
    WHERE purchased = true AND processing_status = 'processing'
    AND updated >= NOW() - INTERVAL '24 hours' ORDER BY id;
"""

Q_DELIV_OPT = """
    select rmd.id, rmd.name, rmd.sku, rmd.mcart_id, rm.tracking_id,
    rmd.hours_to_deliver_after_payment, rmd.hours_to_cancel_after_payment,
    rmd.deliveryoption_id
    from resumeweb_mcart_deliveryoptions rmd
    inner join resumeweb_mcart rm on rmd.mcart_id = rm.id
    where rm.tracking_id is not null and rmd.updated >= now() - interval '24 hours';
"""

Q_SERV_OPT = """
    SELECT * FROM resumeweb_mcart_serviceoptions
    where updated >= NOW() - interval '24 hours';
"""

Q_RESUME = """
    select mcart.id, mcart.owner_uniqid, mcart.tracking_id, rmf."document",
    mcart.purchased, mcart.updated
    from (select * from resumeweb_mcart rm
    where rm.purchased = true and rm.updated >= NOW() - interval '24 hours') mcart
    inner join resumeweb_mcart_fileupload rmf ON rmf.owner_uniqid = mcart.owner_uniqid;
"""

Q_TRACK_TRANSAC_ID_EMAIL = """
    select mcp.paypaltransaction_id, mcp.capture_id, bim.email_address,
    bim.buyer_type, rm.tracking_id, rm.id
    from resumeweb_mcompleted_purchase mcp
    inner join resumeweb_mcart rm on rm.mcompleted_purchase_id = mcp.id
    inner join resumeweb_buyerinfomodel bim on cast(bim.purchase_id as INT) = mcp.id
    where mcp.updated >= now() - interval '24 hours';
"""

Q_MCART_CANCELLED = """
    SELECT * FROM resumeweb_mcart
    WHERE purchased = true AND processing_status = 'cancelled'
    AND updated >= NOW() - INTERVAL '24 hours' ORDER BY id;
"""

Q_REFUND_REQUESTS = """
    SELECT * from prof_candidate_ordercancellationrequest pco
    WHERE pco.created_at >= NOW() - INTERVAL '24 hours';
"""

Q_GUEST_UPLOADED_RESUMES = """
    SELECT *, gen_random_uuid() AS quantum_quasar FROM guestactions_guestresumemodel gg
    WHERE gg.upload_time >= NOW() - INTERVAL '24 hours';
"""
