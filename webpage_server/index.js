const express = require('express');
const vhost = require('vhost');
const app = express();

const testPreviewServer = express();
testPreviewServer.get('/', (req, res) => {
    // const subdomain = req.hostname.split('.');
    // const projectId = subdomain[0] === 'test' ? 'cbe84c38-a76b-4d9c-8bbe-caaaf38323d1' : subdomain[0];
    // const folder = subdomain[1] === 'localdev' ? 'test' : subdomain[1];
    const { id } = req.query;
    const folder = 'test';
    // console.log(`Test Subdomain: ${subdomain}`);
    res.sendFile('index.html', { 
        root: require('path').resolve(__dirname, `../static/${folder}/${id}`),
        headers: { 'Content-Type': 'text/html' }
    });
});

const prodServer = express();
prodServer.get('/', (req, res) => {
    const { id } = req.query;
    // const subdomain = req.hostname.split('.');
    // const projectId = subdomain[0] === 'prod' ? 'cbe84c38-a76b-4d9c-8bbe-caaaf38323d1' : subdomain[0];
    // const folder = subdomain[1] === 'localdev' ? 'prod' : subdomain[1];
    const folder = 'prod';
    // console.log(`Production Subdomain: ${subdomain}`);
    res.sendFile('index.html', { 
        root: require('path').resolve(__dirname, `../static/${folder}/${id}`),
        headers: { 'Content-Type': 'text/html' }
    });
});

app.use(vhost('test.localdev', testPreviewServer));
app.use(vhost('*.test.localdev', testPreviewServer));
app.use(vhost('prod.localdev', prodServer));
app.use(vhost('*.prod.localdev', prodServer));

app.listen(5001, () => console.log('Server running on 5001'));
