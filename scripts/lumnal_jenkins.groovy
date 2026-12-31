// SPDX-License-Identifier: Apache-2.0
//
// Show Jenkins builds on Lumnal, without a change to a job (SYS-003, SYS-004, SYS-033, SYS-034).
// The Jenkins plugin "Groovy Events Listener" runs this text at each event. Guide:
// docs/site/how-to/connect-jenkins.md. Set "Schedule time" of the plugin to 2 minutes.
//
// Lumnal has a certificate that it made itself, so no authority can confirm it. The fingerprint
// does: the token goes only to a device with this public key.

import hudson.model.Run
import java.security.MessageDigest
import java.security.cert.CertificateException
import java.security.cert.X509Certificate
import javax.net.ssl.*

// One line for each Lumnal:
//   url         the address of Lumnal
//   pin         the text after sha256// in the command that Lumnal shows with a new push token
//   credential  the ID of a Jenkins credential of the kind "Secret text", with the push token
//   agent       the name of a build agent: Lumnal shows the last build that used it
//   job         or a pattern for the full name of jobs: Lumnal shows the last change of these jobs
def lights = [
    [url: 'https://192.168.1.50', pin: 'FINGERPRINT', credential: 'lumnal-1', agent: 'runner-1'],
    [url: 'https://192.168.1.51', pin: 'FINGERPRINT', credential: 'lumnal-2', job: 'team-a/.*'],
]

// ---- no change is necessary below this line ----

def states = [SUCCESS: 'success', UNSTABLE: 'unstable', FAILURE: 'failure', ABORTED: 'aborted']
def memory = context
def logger = log

// state null: a sign of life, which does not change the light
def send = { light, state ->
    def store = jenkins.getExtensionList('com.cloudbees.plugins.credentials.SystemCredentialsProvider')
    def token = store ? store[0].credentials.find { it.id == light.credential }?.secret?.plainText : null
    if (!token) {
        logger.warning("Lumnal ${light.url}: no credential of the kind Secret text with the ID ${light.credential}")
        return
    }
    def body = state ? /{"state": "$state"}/ : '{"heartbeat": true}'
    Thread.startDaemon('lumnal') { // a light that is off must not hold up a build
        for (attempt in 1..3) {
            if (state && memory["state ${light.url}".toString()] != state) {
                return // a newer state is on its way
            }
            try {
                def trust = [
                    getAcceptedIssuers: { null },
                    checkClientTrusted: { chain, type -> throw new CertificateException('not used') },
                    checkServerTrusted: { X509Certificate[] chain, String type ->
                        def key = MessageDigest.getInstance('SHA-256').digest(chain[0].publicKey.encoded)
                        if (key.encodeBase64().toString() != light.pin) {
                            throw new CertificateException('another fingerprint')
                        }
                    }] as X509TrustManager
                def tls = SSLContext.getInstance('TLSv1.2')
                tls.init(null, [trust] as TrustManager[], null)
                def c = (HttpsURLConnection) new URL("${light.url}/api/v1/push").openConnection()
                c.SSLSocketFactory = tls.socketFactory
                c.hostnameVerifier = { host, session -> true } as HostnameVerifier // the fingerprint counts
                c.connectTimeout = 5000
                c.readTimeout = 5000
                c.requestMethod = 'POST'
                c.doOutput = true
                c.setRequestProperty('Authorization', "Bearer $token")
                c.setRequestProperty('Content-Type', 'application/json')
                c.outputStream.withStream { it << body }
                if (c.responseCode == 200) {
                    return
                }
                logger.warning("Lumnal ${light.url}: answer ${c.responseCode}")
            } catch (IOException e) {
                logger.warning("Lumnal ${light.url}: $e")
            }
            sleep(2000 * attempt)
        }
    }
}
def show = { light, state ->
    memory["state ${light.url}".toString()] = state
    send(light, state)
}

switch (event) {
    case Event.TASK_STARTED:
        def work = executor.currentExecutable
        def build = work instanceof Run ? work : work?.parentExecutable // a part of a pipeline
        lights.findAll { it.agent && build && it.agent == executor.owner.name }.each {
            memory["build ${it.url}".toString()] = build.externalizableId
            show(it, 'building')
        }
        break
    case Event.JOB_STARTED:
        lights.findAll { it.job && run?.parent?.fullName ==~ it.job }.each { show(it, 'building') }
        break
    case Event.JOB_COMPLETED:
        lights.findAll {
            it.job ? run.parent.fullName ==~ it.job
                   : memory["build ${it.url}".toString()] == run.externalizableId
        }.each { show(it, states[run.result.toString()] ?: 'unknown') }
        break
    case Event.PLUGIN_SCHEDULE: // Lumnal shows an old state as old after 5 minutes
        lights.each { send(it, memory["state ${it.url}".toString()]) }
        break
}
return null
