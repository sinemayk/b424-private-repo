# SQS Hands-on

## Part 1 - Creating Queue, Sending and Receiving Messages

### Step 1: Create Queue

* Go to the `SQS` service on the AWS console.
* Click `Create queue`.

```bash
- **Details**:
    - Type: Standard (Keep default)
    - Name: My-First-Queue

- Discuss Configuration, Access Policy, and Dead-letter Queue (Keep default settings)

- **Configuration**:
    - Visibility Timeout: 30 Seconds (This means when I receive a message, no one else can see it for 30 seconds)
    - Message Retention Period: 4 days (This is the duration the message will be stored in the queue)
    - Delivery Delay: 0 (How long should the message wait before being delivered)
    - Max Message Size: 256 KB
    - Receive Message Wait Time: 0 Seconds (Wait for x seconds to receive the message; if not, move to the next message)

- **Access Policy**: Default
- **Dead-letter Queue**: Disabled (No additional wait time)
- **Redrive Allow Policy**: Default (Which sources can use the dead-letter queue)

- Click `Create queue`.
```

### Step 2: Send Message

* On the My-First-Queue page, click `Send and receive messages`.
* **Send message**:

  * Message body: "This is the first message for SQS."
* Keep the rest as default.
* Click `Send message`.
* **Receive messages**: You should see `Messages available` = 1.

### Step 3: Poll for Messages

* Click `Poll for messages` under `Receive messages`.
* Click on the polled message under `Messages`.
* Show the message.
* Click `Done`.
* Select the polled message and click `Delete` to delete the message.

### Step 4: Populate Queue

* Repeat Step 2 to send 3 new messages consecutively to the queue ("This is the 2nd/3rd/4th message for SQS").
* Show the messages in the queue.
* Repeat Step 3 to poll the messages.
* Delete the messages from the queue.

## Part 2 - Creating Lambda Function to Be Triggered by SQS

### Step 1: Create Lambda Function

* Go to the `Lambda` service on the AWS console.

* Click `Create function`.

* Select `Use a blueprint`.

* Search for `sqs` in the blueprints search bar.

* Select `sqs-poller` and click `Configure`.

* **Basic information**:

  * Function name: sqs-poller
  * Execution role: Create a new role from AWS policy templates (Keep default)
  * Role name: sqs-poller-role
  * Policy templates: Keep the default "Amazon SQS poller permissions"

* **SQS trigger**:

  * SQS queue: My-First-Queue

* Keep the rest as default.

* Click `Create function`.

* Click the `Configuration` tab under the `sqs-poller` function.

* Select `SQS: My-First-Queue` and click `Enable` to enable the trigger. Wait until it shows "Enabled."

### Step 2: Send Message to Invoke Lambda

* Go back to the `SQS` service on the AWS console.
* Send a new message such as "This message is sent from SQS to trigger Lambda" to `My-First-Queue`.
* Show that there is no message left since it has been polled by Lambda.

### Step 3: Check Logs

* Go back to the `CloudWatch` service on the AWS console.
* From the left-hand menu, select `Logs` >> `Log groups`.
* Click on `/aws/lambda/sqs-poller`.
* Click on the log stream and show the message sent from SQS and processed by Lambda.
* Delete/terminate the resources created.
