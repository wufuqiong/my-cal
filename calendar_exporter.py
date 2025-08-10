from Foundation import (
    NSDate,
    NSDefaultRunLoopMode,
    NSRunLoop
)
from PyObjCTools import AppHelper
from EventKit import (
    EKEventStore,
    EKEntityTypeEvent,
    EKAuthorizationStatusNotDetermined,
    EKAuthorizationStatusDenied
)
from datetime import datetime, timedelta, time
import sys
import csv
import os
import argparse

TIME_FORMAT = '2025-08-08 01:00:00'
HEADER_NAME = '名字'
HEADER_TEACHER = '老师'
HEADER_DURATION = '上课时长'
HEADER_START_DATE = '开始时间'
HEADER_END_DATE = '结束时间'
HEADER_COUNT_TYPES = '计费方式'
HEADER_FULL_DAYS = '全天'
HEADER_HALF_DAYS = '半天'
HEADER_CLASSES = '课时数'
HEADER_TIME_RANGE = '统计时间'
HEADER_TOTAL = '合计'
COUNT_TYPE_PACKAGE = '课包'
COUNT_TYPE_DAY = '天'
COUNT_TYPES = [
    COUNT_TYPE_DAY,
    COUNT_TYPE_PACKAGE
]
DEFAULT_COUNT_TYPE = COUNT_TYPE_PACKAGE
PRICE_HALF_DAY = 1600
PRICE_FULL_DAY = 1800

def request_calendar_access():
    event_store = EKEventStore.alloc().init()
    
    status = EKEventStore.authorizationStatusForEntityType_(EKEntityTypeEvent)
    
    if status == EKAuthorizationStatusNotDetermined:
        print("Initial calendar access request. Waiting for user response...")
        
        access_granted = [False]
        timeout = 30  # seconds
        
        def completion_handler(granted, error):
            def stop_loop():
                access_granted[0] = True
                if granted:
                    print("Permission granted ✅")
                else:
                    print("Permission denied ❌")
                    sys.exit(1)
                AppHelper.stopEventLoop()
            
            AppHelper.callAfter(stop_loop)
        
        event_store.requestAccessToEntityType_completion_(
            EKEntityTypeEvent, completion_handler
        )
        
        run_loop = NSRunLoop.currentRunLoop()
        end_date = NSDate.dateWithTimeIntervalSinceNow_(timeout)
        
        while not access_granted[0]:
            # Use the imported constant
            run_loop.runMode_beforeDate_(
                NSDefaultRunLoopMode,  # <-- Now properly defined
                NSDate.dateWithTimeIntervalSinceNow_(0.1)
            )
            if NSDate.date().timeIntervalSince1970() > end_date.timeIntervalSince1970():
                print("Error: Authorization request timed out")
                sys.exit(1)
    
    elif status == EKAuthorizationStatusDenied:
        print("Error: Please enable calendar access in System Settings > Privacy > Calendar")
        sys.exit(1)
    
    return event_store

def get_events_data(event_store, start_date=None, end_date=None):
    if not start_date:
        start_date = datetime.now() - timedelta(days=30)
    if not end_date:
        end_date = datetime.now()
    events_data = []
    time_length = len(TIME_FORMAT)
    try:
        ns_start = NSDate.dateWithTimeIntervalSince1970_(start_date.timestamp())
        ns_end = NSDate.dateWithTimeIntervalSince1970_(end_date.timestamp())
        
        predicate = event_store.predicateForEventsWithStartDate_endDate_calendars_(ns_start, ns_end, None)
        events = event_store.eventsMatchingPredicate_(predicate)
        for event in events:
            title = event.title() or ""
            calendar_name = event.calendar().title() if event.calendar() else ""
            description = event.notes() or ""
            location = event.location() or ""
            
            start_date = event.startDate().description()[0:time_length]
            end_date = event.endDate().description()[0:time_length]
            
            duration = event.endDate().timeIntervalSinceDate_(event.startDate())
            duration_hours = duration / 3600.00
            
            is_recurring = "Yes" if event.hasRecurrenceRules() else "No"
            recurrence_pattern = ""
            if event.hasRecurrenceRules():
                rules = event.recurrenceRules()
                if rules and len(rules) > 0:
                    rule = rules[0]
                    recurrence_pattern = {
                        0: "Day",
                        1: "Week",
                        2: "Month",
                        3: "Year"
                    }.get(rule.frequency(), "Unknown")
            
            events_data.append({
                "title": title,
                "calendar": calendar_name,
                "start_date": start_date,
                "end_date": end_date,
                "duration_hours": duration_hours,
                "is_recurring": is_recurring,
                "recurrence_pattern": recurrence_pattern,
                "description": description.replace('\n', ' ').replace('\r', ''),
                "location": location
            })
    except Exception as e:
        print("Failures found during exporting events from calendar: %s" %(str(e)))
        return None
    return events_data

def write_to_file(data, filename):
    with open(filename, 'w') as f:
        f.write(data)

def dict_to_markdown_table(data):
    if not data:
        return
    
    if isinstance(data, dict):
        return dict_to_markdown_table([data])
        
    # Get headers from first dictionary keys
    headers = list(data[0].keys())
    
    # Create table header
    table = "| " + " | ".join(headers) + " |\n"
    table += "| " + " | ".join(["---"] * len(headers)) + " |\n"
    
    # Add rows
    for item in data:
        row = "| " + " | ".join(str(item.get(h, "")) for h in headers) + " |\n"
        table += row
    return table

    
def write_to_csv(events_data, csv_path):
    headers = [
        "title", "calendar", 
        "start_date", "end_date", "duration_hours",
        "is_recurring", "recurrence_pattern",
        "description", "status", "location"
    ]
    with open(csv_path, 'w', newline='', encoding='utf-8') as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=headers)
        writer.writeheader()
        
        for event in events_data:
            writer.writerow(event)

def parse_date_range(args):
    """
    Parse command line arguments to determine date range
    """
    today = datetime.now()
    
    # Check if --start-date and --end-date are used together
    if (args.start_date and not args.end_date) or (not args.start_date and args.end_date):
        print("Error: --start-date and --end-date must be used together")
        sys.exit(1)
    
    # Handle mutually exclusive arguments
    if args.last_month:
        # Last month range
        first_day_of_current_month = today.replace(day=1)
        last_day_of_last_month = first_day_of_current_month - timedelta(days=1)
        first_day_of_last_month = last_day_of_last_month.replace(day=1)
        return first_day_of_last_month, last_day_of_last_month
    
    elif args.last_30_days:
        # Last 30 days
        return today - timedelta(days=30), today
    
    elif args.last_year:
        # Last full year
        last_year = today.year - 1
        return datetime(last_year, 1, 1), datetime(last_year, 12, 31)
    
    elif args.last_365_days:
        # Last 365 days
        return today - timedelta(days=365), today
    
    elif args.start_date and args.end_date:
        # Custom date range
        return args.start_date, args.end_date
    
    elif args.all_events:
        # Special case: all events don't need date range
        return None, None
    
    else:
        # Last month range
        first_day_of_current_month = today.replace(day=1)
        last_day_of_last_month = first_day_of_current_month - timedelta(days=1)
        first_day_of_last_month = last_day_of_last_month.replace(day=1)
        return first_day_of_last_month, last_day_of_last_month

def read_csv_with_headers(file_path):
    if not os.path.exists(file_path):
        print(f"{file_path} is not existed.")
        return None
    data = []
    try:
        with open(file_path, 'r', newline='', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                data.append(row)
        return data
    except Exception as e:
        print(f"Error reading CSV file: {str(e)}")
        return []

def find_events_for_child(events, child_name):
    result = []
    for event in events:
        if child_name not in event["title"]:
            continue
        result.append(event)
    return result    
    
def parse_children(events, children_info):
    results = {}
    for child in children_info:
        name = child[HEADER_NAME]
        count_type = child[HEADER_COUNT_TYPES]
        if count_type not in COUNT_TYPES:
            print(f"Child {name} with UNKOWN {count_type}, will use default {DEFAULT_COUNT_TYPE}")
            count_type = DEFAULT_COUNT_TYPE
        child_data = find_events_for_child(events, name)
        results[name] = count_children_time(child_data, count_type)
    return results

def count_children_time(child_data, count_type):
    full_days = 0
    half_days = 0
    classes = 0
    pay = 0
    details = []
    dur_time = ""
    if count_type == COUNT_TYPE_DAY:
        date_groups = {}
        for event in child_data:
            dur_time = event["duration_hours"]
            # Parse start and end date strings to datetime
            start_dt = datetime.strptime(event['start_date'], '%Y-%m-%d %H:%M:%S')
            end_dt = datetime.strptime(event['end_date'], '%Y-%m-%d %H:%M:%S')
            date_key = start_dt.date()  # Use date as grouping key
            
            if date_key not in date_groups:
                date_groups[date_key] = {'morning': False, 'afternoon': False}
            
            # Check if class has any time in the morning (before 12:00)
            if start_dt.time() < time(12, 0) or end_dt.time() < time(12, 0):
                date_groups[date_key]['morning'] = True
            
            # Check if class has any time in the afternoon (after 13:00)
            if start_dt.time() >= time(13, 0) or end_dt.time() > time(13, 0):
                date_groups[date_key]['afternoon'] = True
        
        for date_data in date_groups.values():
            if date_data['morning'] and date_data['afternoon']:
                full_days += 1
            elif date_data['morning'] or date_data['afternoon']:
                half_days += 1
            details.append({
                HEADER_TEACHER: event["calendar"],
                HEADER_START_DATE: event["start_date"],
                HEADER_END_DATE: event["end_date"],
                HEADER_DURATION: f"{dur_time} hours"
            })
        pay = f"{full_days} x {PRICE_FULL_DAY} + {half_days} x {PRICE_HALF_DAY} = {full_days*PRICE_FULL_DAY+half_days*PRICE_HALF_DAY}"
    elif count_type == COUNT_TYPE_PACKAGE:
        for event in child_data:
            dur_time = event["duration_hours"]
            classes += int(dur_time)
            if dur_time % 1 > 0.5:
                classes += 1
            details.append({
                HEADER_TEACHER: event["calendar"],
                HEADER_START_DATE: event["start_date"],
                HEADER_END_DATE: event["end_date"],
                HEADER_DURATION: f"{dur_time} hours"
            })
    return {
        'full_days': full_days,
        'half_days': half_days,
        'classes': classes,
        'pay': pay,
        'details': details,
        'count_type': count_type
    }

def write_to_markdown(children_data, date_range_str, output_file):
    md_data = []
    md_data.append(f"# {date_range_str}")
    for child in children_data:
        value = children_data[child]
        md_data.append(f"### {child}")

        if value['count_type'] in COUNT_TYPE_PACKAGE:
            md_data.append(dict_to_markdown_table({
                HEADER_NAME: child,
                HEADER_TIME_RANGE: date_range_str,
                HEADER_CLASSES: value['classes']
            }))
        elif value['count_type'] in COUNT_TYPE_DAY:
            md_data.append(dict_to_markdown_table({
                HEADER_NAME: child,
                HEADER_TIME_RANGE: date_range_str,
                HEADER_HALF_DAYS: value['half_days'],
                HEADER_FULL_DAYS: value['full_days'],
                HEADER_TOTAL: value['pay']
            }))
        md_data.append(dict_to_markdown_table(value['details']))
        md_data.append("------")
        md_data.append("\n\r")
    output_str = "\n".join(md_data)
    write_to_file(output_str, output_file)
    print(f"Writing to {output_file}")

def get_all_events(event_store):
    """
    Get all events in the calendar (ignore date range)
    """
    try:
        earliest_date = NSDate.dateWithTimeIntervalSince1970_(0)  # 1970-01-01
        latest_date = NSDate.dateWithTimeIntervalSince1970_(4102444800)  # 2100-01-01
        
        predicate = event_store.predicateForEventsWithStartDate_endDate_calendars_(
            earliest_date, latest_date, None
        )
        
        return event_store.eventsMatchingPredicate_(predicate)
    
    except Exception as e:
        print(f"Error getting all events: {str(e)}")
        return []

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Calendar Exporter')
    
    # Create command line argument parser
    parser = argparse.ArgumentParser(description='Export calendar events to CSV')
    
    # Add date range parameters
    date_group = parser.add_mutually_exclusive_group()
    date_group.add_argument('--start-date', type=lambda s: datetime.strptime(s, '%Y-%m-%d'), 
                            help='Start date (format: YYYY-MM-DD) - must be used with --end-date')
    date_group.add_argument('--end-date', type=lambda s: datetime.strptime(s, '%Y-%m-%d'), 
                            help='End date (format: YYYY-MM-DD) - must be used with --start-date')
    date_group.add_argument('--last-month', action='store_true', 
                           help='Export data from last month')
    date_group.add_argument('--last-30-days', action='store_true', 
                           help='Export data from last 30 days')
    date_group.add_argument('--last-year', action='store_true', 
                           help='Export data from last year')
    date_group.add_argument('--last-365-days', action='store_true', 
                           help='Export data from last 365 days')
    date_group.add_argument('--all-events', action='store_true',
                           help='Export all events (ignore date range)')
    
    # Add output path parameter
    parser.add_argument('--output', type=str, 
                        help='Specify output CSV file path')
    parser.add_argument('--children-info', type=str,
                        help='Children information stored in a file')
    
    # Parse command line arguments
    args = parser.parse_args()
    
    event_store = request_calendar_access()
    
    # Get event data
    if args.all_events:
        print("Getting all calendar events...")
        events = get_all_events(event_store)
    else:
        # Parse date range
        start_date, end_date = parse_date_range(args)
        
        # For all events case, start_date and end_date will be None
        if start_date is None and end_date is None:
            print("Getting all calendar events...")
            events = get_all_events(event_store)
        else:
            print(f"Query date range: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
            events = get_events_data(event_store, start_date=start_date, end_date=end_date)

    if not events:
        print("Failed to get events.")
        sys.exit(0)
    
    date_range_str = f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
    formatted_time = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    if args.children_info:
        children_info = read_csv_with_headers(args.children_info)
        if not children_info:
            print("Failed to get children info.")
            sys.exit(0)
        children_data = parse_children(events, children_info)
        write_to_markdown(children_data, date_range_str, f"children_result_{formatted_time}.md")
    
    # Write the events to csv
    if args.output:
        csv_path = args.output
    else:
        csv_path = f"calendar_export_{formatted_time}.csv"
    
    print(f"Successfully got {len(events)} events.")
    write_to_csv(events, csv_path)
    print(f"Saved in path: {csv_path}")
    print(f"Date range {date_range_str}")

        

