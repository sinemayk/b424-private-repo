# Hands-on CW-01 : Setting Cloudwatch Alarm Events, and Logging

Purpose of the this hands-on training is to create Dashboard, Cloudwatch Alarm, configure Events option and set Logging up.

## Learning Outcomes

At the end of the this hands-on training, students will be able to;

- create Cloudwatch Dashboard.

- settings Cloudwatch metrics.

- create an Alarm.

- create an Events.

- configure Logging with Agent.


## Outline

- Part 1 - Prep - Launching an Instance

- Part 2 - Creating a Cloudwatch dashboard

- Part 3 - Creating an Alarm

- Part 4 - Creating an Events with Lambda

- Part 5 - Configure Logging with Agent 

## Part 1 - Prep - Launching an Instance

STEP 1 : Create a EC2

- Go to EC2 menu using AWS console

- Launch an Instance
- Configuration of instance.

```text
AMI             : Amazon Linux 2023 AMI
Instance Type   : t3.micro
Tag             :
    Key         : Name
    Value       : Cloudwatch_Instance
Security Group ---> Allows ssh, http, https to anywhere
Advanced Details
Detailed CloudWatch monitoring: Select "Enable"
```
- Set user data.

```bash
#!/bin/bash
dnf update -y
dnf install nginx -y
dnf install git -y
systemctl start nginx
cd /usr/share/nginx/html
git clone https://github.com/techproedu/designer.git
chmod -R 777 /usr/share/nginx/html
rm index.html
cp -R ./designer/. .
systemctl restart nginx
systemctl enable nginx
```

## Part 2 - Creating a Cloudwatch dashboard

STEP 1: Create Dashboard

- Go to the Cloudwatch Service from AWS console.

- Select Dashboards from left hand pane

- Click "Create Dashboard"
```
Dashboard Name: techproed_Dashboard
```

- Select a widget type to configure as "Line"  ---> Next

- Select "Metrics"  ----> Tap configure button

- Select "EC2" as a metrics

- Select "Per-instance" metrics

- Select "Cloudwatch_Instance", "CPUUtilization"  ---> Click "create widget"
 Click "save"

STEP 2: Upload Stress tool on EC2

- Connect to the EC2 via ssh

- Upload Stress tool and run it

```bash
sudo yum install -y stress
stress --cpu 100 --timeout 20000 
```

- It takes a while to install stress

- Show that EC2 CPUUtilization Metrics increased

- go to terminal and stop the stress tool using "Ctrl+C" command

## Part 3 - Create an Alarm.

- Select Alarms on left hand pane

- click "Create Alarm"

- Click "Select metric"

- Select Metric  ---> EC2 ---> Per-Instance Metrics ---> Instance ID ---> "CPUUtilization" ---> Select metric

```bash
Metric      : change "period" to 1 minute and keep remaining as default
Conditions  : 
  - Treshold Type                 : Static
  - Whenever CPUUtilization is... : Greater
  - than...                       : 60
```

- click next

```bash
Notification:
  - Alarm state trigger : In alarm
  Send a notification to the following SNS topic : 
    - Create new topic
      - Create a new topic… : techpro-alarm
      - Email endpoints that will receive the notification…
: <your email address>
    - create topic

EC2 action
  - Alarm state trigger
    - In alarm ---> Select "Stop Instance"
```

- click next

- Alarm Name  : My First Cloudwatch Alarm
  Description : My First Cloudwatch Alarm

- click next --- > review and click create alarm

- go to email box and confirm the e-mail sent by AWS Cloudwatch service

- go to the terminal and connect EC2 instance via ssh

- start the stress tool:

```bash
stress --cpu 100 --timeout 20000
```
- Go to dashboard and check the EC2 metrics

- you will receive a alarm message to your email and this message trigger to stop your EC2 Instance.

- go to EC2 instance list and show the stopped instance 

- delete Alarm

- restart this instance.

### Part 4 - CloudWatch Events with Lambda

#### Step 1: Create Role

- Go to IAM console a create Policy named "start-stop-instance" including these json script seen below:

```bash
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "logs:CreateLogGroup",
                "logs:CreateLogStream",
                "logs:PutLogEvents"
            ],
            "Resource": "arn:aws:logs:*:*:*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "ec2:Start*",
                "ec2:Stop*"
            ],
            "Resource": "*"
        }
    ]
}

```
- then create a IAM Role that will be used in Lambda Function 

- Click Roles on left hand pane

- click create role

- select Lambda ---> click next permission

- select newly created Policy named "start-stop-instance"  ---> Next

- Add tags ---> Next

- Review
	- Role Name :start-stop-instance
  - Role Description: start-stop-instance
 -lambda
- click create role

#### Step 2: Creating Stop Lambda Functions

- Go to Lambda Service on AWS Console

- Functions ----> Create Lambda function
```text
1. Select Author from scratch
  Name: Stop_Instance
  Runtime: Python 3.9
  Role: 
    Existing Role: "start-stop instance"
  Click 'Create function'
```

- Configuration of Function Code

- In the sub-menu of configuration go to the "Function code section" and paste code seen below

```python
import boto3
region = 'us-east-1'
instances = ['i-02c107da60f5dad15']#DON'T FORGET TO CHANGE ME
ec2 = boto3.client('ec2', region_name=region)

def lambda_handler(event, context):
    ec2.stop_instances(InstanceIds=instances)
    print('stopped your instances: ' + str(instances))

```
- Don't forget to change Instance ID in the Code. 

- Click "DEPLOY" button


#### Step 3 Testing your function - Create test event

Click 'Test' button and opening page Configure test events
```
Select: Create new test event
Event template: Hello World
Event name: teststop
Input test event as;

{}

Click 'Create'
Click 'Test'
```
You will see the message Execution result: 

- Than check the EC2 instance that it it stopped. 

#### Step 4: Creating Start Lambda Functions

- Go to Lambda Service on AWS Console

- Functions ----> Create Lambda function
```text
1. Select Author from scratch
  Name: Start_Instance
  Runtime: Python 3.9
  Role: 
    Existing Role: "start-stop-instance"
  Click 'Create function'
```

- Configuration of Function Code

- In the sub-menu of configuration go to the "Function code section" and paste code seen below

```python
import boto3
region = 'us-east-1'
instances = ['i-02c107da60f5dad15'] # Don't forget to change Instance ID in the Code.
ec2 = boto3.client('ec2', region_name=region)

def lambda_handler(event, context):
    ec2.start_instances(InstanceIds=instances)
    print('started your instances: ' + str(instances))
```

- Don't forget to change Instance ID in the Code. 

- Click "DEPLOY" button

#### Step 5 Testing your function - Create test event

Click 'Test' button and opening page Configure test events
```
Select: Create new test event
Event template: Hello World
Event name: teststart
Input test event as;

{}

Click 'Create'
Click 'Test'
```
You will see the message Execution result: 

- Than check the EC2 instance that it will be restarted thanks to the Lambda 

#### Step 6 Creating Stop-Cloudwatch Event

- Go to the CloudWatch Console and from left hand menu under the Event sub-section
- Click on "Rules" 
Event Bus -------> Default(keep it as is)
Rules     -------> Create Rule 
Click on "Create Rule"
```
- Name                   : event_stop
- Description - optional : event_stop
- Event Bus              : Default(keep it as is)
- Rule type              : "Schedule"
--------> Continue to create rule
```
- Click on Next

- Define schedule

```text
- Sample event     :  Keep it as is
- Schedule pattern : A fine-grained schedule 
                    Cron expression: 45 19 * * ? * 
                    Note: (- Explain the cron parameters. 
                           - Choose Local Time 
                           - Change cron expression according to session time to be triggered within 3 minutes.)

```

- Click on "Next: "

- Select the Target parameters:

```text
Targets: 
- AWS service
- Select Target: Lambda Function
                   - Function: Stop_Instance

```
- Click on "Next "
- Click "Configure tags"
- Click "Create Rule."

Show the Instance state that Event is gonna stop instance. 

#### Step 7 Creating Start-Cloudwatch Event

- Go to the CloudWatch Console and from left hand menu under the Event sub-section
- Click on "Amazon EventBridgeGo" 
Event Bus -------> Default(keep it as is)
Rules     -------> Create Rule 
Click on "Create Rule"
```
- Name                   : event_start
- Description - optional : event_start
- Event Bus              : Default(keep it as is)
- Rule type              : "Schedule"
- Continue to "Create rule" (Left Bottom)>>> Not EventBridge Scheduler!!!!!!!
```
- Click on Next

- Define schedule

```text
- Sample event     :  Keep it as is
- Schedule pattern : A fine-grained schedule 
                    Cron expression: 50 19 * * ? * 
                    Note: (- Explain the cron parameters. 
                           - Choose Local Time 
                           - Change cron expression according to session time to be triggered within 3 minutes.)

```

- Click on "Next: "

- Select the Target parameters:

```text
Targets: 
- AWS service
- Select Target: Lambda Function
                   - Function: Start_Instance

```
- Click on "Next "
- Click "Configure Details"
- Click "Create Rule."

- Show the Instance state that Event is gonna start instance. 

event Delete

### Part 5 - Configure Logging with Agent 

# Part 5 - Configure Nginx Logging with CloudWatch Agent

## Objective

In this hands-on, we will configure an EC2 instance to send **Nginx access logs** and **Nginx error logs** to **Amazon CloudWatch Logs** by using the **Amazon CloudWatch Agent**.

By the end of this lab, students should be able to:

* Launch an Amazon Linux 2023 EC2 instance
* Install and run Nginx
* Attach an IAM role for CloudWatch Agent
* Install the CloudWatch Agent
* Configure the agent to collect Nginx logs
* Verify `AccessLog` and `ErrorLog` log groups in CloudWatch

---

# STEP 1: Create an EC2 Instance

Go to the **EC2** service in the AWS Console and launch a new instance.

Use the following configuration:

```text
Name tag        : Cloudwatch_Log
AMI             : Amazon Linux 2023
Instance type   : t3.micro or t3.micro
Key pair        : Select your key pair
Security group  : Allow SSH from anywhere
                  Allow HTTP from anywhere
```

Recommended security group rules:

```text
SSH   TCP 22   0.0.0.0/0
HTTP  TCP 80   0.0.0.0/0
```

Avoid using **Allow all traffic from anywhere** in real environments. For classroom practice, HTTP from anywhere is enough to test the Nginx website.

---

## User Data

Paste the following user data while launching the instance:

```bash
#!/bin/bash
dnf update -y
dnf install nginx git -y

systemctl start nginx
systemctl enable nginx

cd /usr/share/nginx/html
git clone https://github.com/techproedu/designer.git

rm -f index.html
cp -R ./designer/. .

systemctl restart nginx
```

After the instance is running, open the public IP address in your browser:

```text
http://<your-ec2-public-ip>
```

You should see the website.

---

# STEP 2: Create an IAM Role for CloudWatch Agent

The EC2 instance needs permission to send logs and metrics to CloudWatch.

Go to:

```text
IAM → Roles → Create role
```

Choose:

```text
Trusted entity type : AWS service
Use case            : EC2
```

Attach this policy:

```text
CloudWatchAgentServerPolicy
```

Role name:

```text
techpro-cloudwatch-agent-role
```

Then attach the role to your EC2 instance:

```text
EC2 → Instances → Select Cloudwatch_Log
Actions → Security → Modify IAM role
```

Select:

```text
techpro-cloudwatch-agent-role
```

Click **Update IAM role**.

---

# STEP 3: Connect to the EC2 Instance

Connect using SSH:

```bash
ssh -i /path/to/your/key.pem ec2-user@<your-ec2-public-ip>
```

Become root if needed:

```bash
sudo su
```

Check that the operating system is Amazon Linux 2023:

```bash
cat /etc/os-release
```

You should see:

```text
Amazon Linux 2023
```

---

# STEP 4: Check Nginx Logs Locally

Before sending logs to CloudWatch, make sure Nginx is creating log files.

Run:

```bash
ls -l /var/log/nginx/
```

You should see files like:

```text
access.log
error.log
```

Check the access log:

```bash
tail -n 20 /var/log/nginx/access.log
```

If `access.log` is empty, visit the website from your browser:

```text
http://<your-ec2-public-ip>
```

Or run this from the EC2 instance:

```bash
curl http://localhost
```

Then check the access log again:

```bash
tail -n 20 /var/log/nginx/access.log
```

---

# STEP 5: Install the CloudWatch Agent

Install the CloudWatch Agent:

```bash
sudo dnf install -y amazon-cloudwatch-agent
```

Check the installation directory:

```bash
ls /opt/aws/amazon-cloudwatch-agent/
```

---

# STEP 6: Create the CloudWatch Agent Configuration File

Go to the CloudWatch Agent configuration directory:

```bash
cd /opt/aws/amazon-cloudwatch-agent/etc/
```

Create or edit the config file:

```bash
sudo vim amazon-cloudwatch-agent.json
```

Paste the following full configuration:

```json
{
  "agent": {
    "metrics_collection_interval": 60
  },
  "metrics": {
    "namespace": "CWAgent",
    "append_dimensions": {
      "InstanceId": "${aws:InstanceId}"
    },
    "metrics_collected": {
      "mem": {
        "measurement": [
          "mem_used_percent"
        ]
      },
      "disk": {
        "measurement": [
          "used_percent"
        ],
        "resources": [
          "/"
        ]
      }
    }
  },
  "logs": {
    "logs_collected": {
      "files": {
        "collect_list": [
          {
            "log_stream_name": "{instance_id}",
            "log_group_name": "AccessLog",
            "file_path": "/var/log/nginx/access.log",
            "timestamp_format": "%b %d %H:%M:%S"
          },
          {
            "log_stream_name": "{instance_id}",
            "log_group_name": "ErrorLog",
            "file_path": "/var/log/nginx/error.log",
            "timestamp_format": "%b %d %H:%M:%S"
          }
        ]
      }
    }
  }
}
```

Save and exit:

```text
:wq
```
Alternative (OPTIONAL):
* After installation, run the configuration wizard for the CloudWatch Agent:

  ```bash
  sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-config-wizard
  ```

* Follow the prompts in the configuration wizard to configure the CloudWatch Agent for logging. The wizard will help you set up the log groups and logs you want to collect.
---

# STEP 7: Validate the JSON File

Run:

```bash
python3 -m json.tool /opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json
```

If the JSON is valid, it will print the formatted JSON output.

If there is an error, fix the JSON before continuing.

---

# STEP 8: Start the CloudWatch Agent with fetch-config

Do not start the agent only with `systemctl start` for the first configuration.

Use `fetch-config`:

```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl \
  -a fetch-config \
  -m ec2 \
  -s \
  -c file:/opt/aws/amazon-cloudwatch-agent/etc/amazon-cloudwatch-agent.json
```

Command explanation:

```text
-a fetch-config  → Load the configuration file
-m ec2           → The agent is running on an EC2 instance
-s               → Start the agent
-c file:...      → Use this local configuration file
```
* After installation, run the configuration wizard for the CloudWatch Agent:

  ```bash
  sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-config-wizard
  
---

# STEP 9: Check CloudWatch Agent Status

Run:

```bash
sudo systemctl status amazon-cloudwatch-agent
```

Expected result:

```text
Active: active (running)
```

You can also check with:

```bash
sudo /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status
```

---

# STEP 10: Check Agent Logs for Troubleshooting

If the agent does not work, check the agent log:

```bash
sudo tail -n 50 /opt/aws/amazon-cloudwatch-agent/logs/amazon-cloudwatch-agent.log
```

Also check systemd logs:

```bash
sudo journalctl -u amazon-cloudwatch-agent -n 50 --no-pager
```

If there is a validation problem, check:

```bash
sudo cat /opt/aws/amazon-cloudwatch-agent/logs/configuration-validation.log
```

---

# STEP 11: Generate Nginx Access Logs

Open the website in your browser:

```text
http://<your-ec2-public-ip>
```

Or run:

```bash
curl http://localhost
```

Check that the access log has new entries:

```bash
sudo tail -n 20 /var/log/nginx/access.log
```

The error log may already have content:

```bash
sudo tail -n 20 /var/log/nginx/error.log
```

---

# STEP 12: Verify Logs in CloudWatch

Go to:

```text
CloudWatch → Logs → Log groups
```

You should see these log groups:

```text
AccessLog
ErrorLog
```

Open:

```text
AccessLog
```

Then open the log stream. The stream name should be the EC2 instance ID, for example:

```text
i-0123456789abcdef0
```

You should see Nginx access log entries.

Then open:

```text
ErrorLog
```

You should see Nginx error log entries if the error log file has content.

---