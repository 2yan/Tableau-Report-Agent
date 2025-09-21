
import tableauserverclient as TSC
import requests
import os 
import pandas as pd
from io import BytesIO

cache = {}
def get_creds(server_url):
    global cache
    if server_url not in cache.keys():
            
        headers = {'Authorization': os.getenv('AUTH_PASSWORD', 'YOUR_AUTH_PASSWORD')}    
        # Mock tableau credentials - replace with your authentication method
        r = {'https://your-tableau-server.com': {
            'username': os.getenv('TABLEAU_USERNAME', 'YOUR_TABLEAU_USER'),
            'password': os.getenv('TABLEAU_PASSWORD', 'YOUR_TABLEAU_PASSWORD')
        }}
        if server_url not in r.json().keys():
            raise ValueError(f'Server URL: {server_url}  NOT FOUND: Available Values are  ' + ' OR '.join(r.json().keys()))
        cache[server_url] = r.json()
        
    tableau_creds = cache[server_url]
    server_creds = tableau_creds[server_url]
    return server_creds['username'], server_creds['password']


def get_server(server_url):
    username, password = get_creds(server_url)
    # Configure tableau auth based on your server setup
    if 'your-company.com' in server_url:
        tableau_auth = TSC.TableauAuth(username, password, site_id='YOUR_SITE_ID')
    else: 
        tableau_auth = TSC.TableauAuth(username, password)
        
    server = TSC.Server(server_url)
    server.version = '3.19'
    server.use_server_version()
    server.add_http_options({'verify': False})
    server.auth.sign_in(tableau_auth)
    server.auth.sign_out()
    return server, tableau_auth 
    

def get_data(workbook_name, server_url):
    server, auth = get_server(server_url)
    
    with server.auth.sign_in(auth):
        req_option = TSC.RequestOptions()
        req_option.filter.add(TSC.Filter(TSC.RequestOptions.Field.Name,
                                         TSC.RequestOptions.Operator.Equals,
                                         workbook_name))
        
        workbooks, page = server.workbooks.get(req_option)
        
        datas = []
        if len(workbooks) == 0: 
            raise ValueError(f'WORKBOOK: {workbook_name} NOT FOUND on {server_url}')
            
        if len(workbooks) > 1:
            raise ValueError(f'Multiple Workbooks with the name: {workbook_name} found')
            
        for workbook in workbooks: 
            if workbook.name == workbook_name:
                server.workbooks.populate_views(workbook)
                for view in workbook.views:               
                    print(f'{view.name}:')
                    datas.append(f'{view.name}:')
                    server.views.populate_csv(view)
                    raw_data = next(view.csv)
                    data = pd.read_csv(BytesIO(raw_data))
                    data = data.set_index(data.columns[0], drop = True)
                    print(data,'\n')
                    datas.append(data)
                    datas.append('\n')
        if len(datas) == 0:
            raise ValueError(f'No view found in workbook : {workbook_name}')
            
    return datas



def manage_schedule(schedule_name,server_url ,action):
    if action not in ['pause', 'resume']:
        return 'Action must be either pause or resume'
    # Sign in to the server
    server, tableau_auth = get_server(server_url)
    
    with server.auth.sign_in(tableau_auth):
        # Query for all the schedules
        all_schedules, pagination_item = server.schedules.get()

        # Find the schedule with the name 'schedule_x'
        schedule = next((s for s in all_schedules if s.name == schedule_name), None)

        if schedule:
            if action == 'pause':
                # Change the state of the schedule to 'Suspended'
                schedule.state = TSC.ScheduleItem.State.Suspended
                server.schedules.update(schedule)
                return f"Schedule '{schedule_name}' has been paused."
            
            elif action == 'resume':
                # Change the state of the schedule to 'Active'
                schedule.state = TSC.ScheduleItem.State.Active
                server.schedules.update(schedule)
                return f"Schedule '{schedule_name}' has been resumed."
            
            elif action == 'run':
                # Run associated tasks immediately
                tasks, pagination_item = server.tasks.get()
                for task in tasks:
                    if task.schedule_id == schedule.id:
                        server.tasks.run(task)
                        return f"Task '{task.id}' associated with schedule '{schedule_name}' is triggered to run immediately."
        else:
            raise ValueError( f"No schedule with the name '{schedule_name}' found." )
