"""Calendar from completed HoopR box scores, independent of event coverage."""
from datetime import date

def player_calendar(boxes, player, cutoff):
    cutoff=date.fromisoformat(cutoff)
    unique={}
    for row in boxes:
        if str(row["athlete_id"])!=str(player): continue
        day=date.fromisoformat(str(row["game_date"])[:10])
        if day>=cutoff: continue
        dnp=row["did_not_play"]
        if type(dnp) is not bool: raise ValueError("Unknown participation")
        game=str(row["game_id"])
        record={"Game_ID":game,"GAME_DATE":day.isoformat(),"played":not dnp}
        if game in unique and unique[game]!=record: raise ValueError("Conflicting box score")
        unique[game]=record
    return sorted(unique.values(),key=lambda r:(r["GAME_DATE"],r["Game_ID"]),reverse=True)

def report_from_boxes(db,boxes,player,period,fields,line,side,cutoff):
    from period_history import report_period
    return report_period(db,"hoopr",str(player),period,player_calendar(boxes,player,cutoff),fields,line,side,cutoff)
