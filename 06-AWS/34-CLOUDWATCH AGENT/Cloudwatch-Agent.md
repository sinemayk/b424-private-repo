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