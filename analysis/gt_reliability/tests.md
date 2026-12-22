# Test cases for the independent ground-truth check

Each section shows the test artifact exactly as the first author saw it when writing the ground truth
(the test case with its imports and shared setup, from `Data/Test_Case`).

## 1. pytest_api/REMOTE_FILE_test__1 (API)

File: [Data/Test_Case/pytest_api/REMOTE_FILE_test__1.py](../../Data/Test_Case/pytest_api/REMOTE_FILE_test__1.py)

```python
import pytest
import requests.exceptions

from flojoy import Image, DataFrame, Grayscale

FLOJOY_LOCAL_FILE_SYSTEM_ASSETS_URL = "https://raw.githubusercontent.com/flojoy-ai/nodes/22908c9fbee6b923b10d36091be31c05c9b74e03/LOADERS/LOCAL_FILE_SYSTEM/LOCAL_FILE/assets"  # noqa: E501


@pytest.mark.parametrize(
    "file_type, output_type, file_url",
    [
        ("Image", Image, f"{FLOJOY_LOCAL_FILE_SYSTEM_ASSETS_URL}/astronaut.png"),
        ("Grayscale", Grayscale, f"{FLOJOY_LOCAL_FILE_SYSTEM_ASSETS_URL}/camera.png"),
        ("CSV", DataFrame, f"{FLOJOY_LOCAL_FILE_SYSTEM_ASSETS_URL}/iris_test.csv"),
        ("JSON", DataFrame, f"{FLOJOY_LOCAL_FILE_SYSTEM_ASSETS_URL}/employees.json"),
        ("XML", DataFrame, f"{FLOJOY_LOCAL_FILE_SYSTEM_ASSETS_URL}/menu.xml"),
    ],
)
def test_REMOTE_FILE_valid_usage(
    mock_flojoy_decorator, file_type, output_type, file_url
):
    import REMOTE_FILE

    output = REMOTE_FILE.REMOTE_FILE(file_url=file_url, file_type=file_type)
    assert isinstance(output, output_type)
```

## 2. pytest_api/test__6 (API)

File: [Data/Test_Case/pytest_api/test__6.py](../../Data/Test_Case/pytest_api/test__6.py)

```python
import unittest
import requests

from tests import Server, WorkshopTest
from tests.test_workshop.DeleteWorkshop import DeleteWorkshop, DeleteWorkshopRepBody


class TestDeleteWorkshop(unittest.TestCase):

    def setUp(self):
        WorkshopTest().clean()

    def test_api_ok(self):
        """ Default case.

        Return
            200 - Workshop Deleted.
        """
        """ env """
        tc_workshop1 = WorkshopTest(name="qaRHR_name1").insert()
        tc_workshop2 = WorkshopTest(name="qaRHR_name2").insert()
        tc_id = tc_workshop1.id
        """ call api """
        url = f'{Server.main_url}/{DeleteWorkshop.url}/{tc_id}'
        response = requests.delete(url, verify=False)
        response_body = DeleteWorkshopRepBody(**response.json())
        """ assert """
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Content-Type"], "application/json")
        self.assertEqual(response_body.status, 200)
        self.assertEqual(response_body.msg, DeleteWorkshop.msg_success)
        self.assertEqual(response_body.data, DeleteWorkshopRepBody.data_expected(tc_workshop1))
        self.assertNotIn("detail", response_body)
        """ check bdd"""
        tc_workshop1.check_doesnt_exist_by_id()
        tc_workshop2.check_data_by_id()

    @classmethod
    def tearDownClass(cls):
        cls.setUp(TestDeleteWorkshop())


if __name__ == '__main__':
    unittest.main()
```

## 3. supertest/api.test_1_2 (API)

File: [Data/Test_Case/supertest/api.test_1_2.js](../../Data/Test_Case/supertest/api.test_1_2.js)

```js
const request = require('supertest');
const app = require('../server');

describe('Books API', () => {

    // GET by valid ID
    test('GET /api/books/:id should return a book', async () => {
        const res = await request(app).get('/api/books/1');
        expect(res.statusCode).toBe(200);
        expect(res.body.id).toBe(1);
    });

});
```

## 4. supertest/api.test_1_3 (API)

File: [Data/Test_Case/supertest/api.test_1_3.js](../../Data/Test_Case/supertest/api.test_1_3.js)

```js
const request = require('supertest');
const app = require('../server');

describe('Books API', () => {

    // GET invalid ID
    test('GET /api/books/:id should return 404 for invalid ID', async () => {
        const res = await request(app).get('/api/books/999');
        expect(res.statusCode).toBe(404);
    });

});
```

## 5. supertest/dog.test_4 (API)

File: [Data/Test_Case/supertest/dog.test_4.js](../../Data/Test_Case/supertest/dog.test_4.js)

```js
const request = require('supertest');
const mongoose = require('mongoose');
const { MongoMemoryServer } = require('mongodb-memory-server');
const bcrypt = require('bcrypt');
const app = require('./app'); // Import your Express app
const User = require('./models/users');

let mongoServer;

beforeAll(async () => {
  await mongoose.disconnect();
  mongoServer = await MongoMemoryServer.create();

  const mongoUri = await mongoServer.getUri();
  await mongoose.connect(mongoUri);
});

afterAll(async () => {
  await mongoose.connection.close();
  await mongoServer.stop();
});

describe('POST /users/connection', () => {
  let userEmail;
  let userPassword;
  let userToken;
  let userName;

  beforeEach(async () => {
    userName = 'Ranni';
    userEmail = 'ranni@mail.fr';
    userPassword = '123';
    userToken = '6lHCyi-6Vg8QDMhR3ZXBKlQNU070hQvS';

    const hashedPassword = bcrypt.hashSync(userPassword, 10);

    await User.create({
      email: userEmail,
      password: hashedPassword,
      token: userToken,
      username: userName,
    });
  });

  it('should return an error if the user is not found', async () => {
    const response = await request(app)
      .post('/users/connection')
      .send({
        email: 'nonexistent@example.com',
        password: userPassword,
      });

    expect(response.status).toBe(200);
    expect(response.body.result).toBe(false);
    expect(response.body.error).toBe('User not found or wrong password');
  });
});
```

## 6. supertest/send_message.test_2 (API)

File: [Data/Test_Case/supertest/send_message.test_2.js](../../Data/Test_Case/supertest/send_message.test_2.js)

```js
const createServer = require("./App")
const request = require("supertest");
const app = require("./App");

  describe('POST /send-message', function() {
    it('responds with json', function(done) {
      request(app)
        .post('/send-message')
        .send({"sender": "testing", 
            "registrationIds": ["b2d0e95bfce054a3d220da12280cfdbb15274a1a9e5a02e5618c72b6ee32d0e2b"], 
            "data": {"topic":"com.whatever.test","mydata":"12341234","aps":{"alert":"hello"}}
        })
        .set('Accept', 'application/json')
        .expect('Content-Type', /json/)
        .expect(200, done);
    });
  });
```

## 7. cucumber/US06_2 (BDD)

File: [Data/Test_Case/cucumber/US06_2.feature](../../Data/Test_Case/cucumber/US06_2.feature)

```gherkin
Feature: US06 - Alertas Automatizadas sobre condiciones críticas

  Scenario: Alerta por evento climático
    Given que se pronostica una helada, 
    When el evento se acerca, 
    Then se envía una notificación para prevenir daños.

    Examples:
    
    | Pronostico climatico con evento extremo resivido |
    | Notificar al usuario sobre el pronostico climaco con un evento extremo |

    | Alerta de notificacion al Usuario: |
    | Pronostico climatico extremo en la zona de cultivo, revise las medidas preventivas para perdias minimas en tus cultivos |    
```

## 8. cucumber/US13_2 (BDD)

File: [Data/Test_Case/cucumber/US13_2.feature](../../Data/Test_Case/cucumber/US13_2.feature)

```gherkin
Feature: US13 - Accesibilidad y navegación inicial

  Scenario: Ver detalles de una planta
    Given que el usuario encuentre la planta buscada en el navegador, 
    When haga click en la planta deseada,
    Then le abrirá una página detallada sobre las necesidades y propiedades de esta planta.

    Examples:

    | Nombre de la planta seleccionada |
    | Foto de la plaanta seleccionada |
    | Datos basicos |
    | Necesidades de la planta |
    | Datos especificos de la planta |
```

## 9. cucumber/main_1 (BDD)

File: [Data/Test_Case/cucumber/main_1.feature](../../Data/Test_Case/cucumber/main_1.feature)

```gherkin
Feature: Start wood processing machine
  Scenario: User starts the machine
    Given the wood processing machine is turned off
    When the user presses the power button
    Then the machine should turn on
    And the indicator light should be green
```

## 10. cypress/Game.cy (Browser Automation)

File: [Data/Test_Case/cypress/Game.cy.js](../../Data/Test_Case/cypress/Game.cy.js)

```js
/// <reference types="cypress" />
import React from 'react'
import './App.css'
import { Game } from './Game'
import { SudokuProvider } from './context/SudokuContext'
import { WinProvider, WinContext } from './context/WinContext'
import { starting, solved } from '../cypress/fixtures/sudoku.json'

describe('Game', () => {
  it('plays the game', () => {
    // mount the component with the starting and solved arrays
    cy.mount(
      <SudokuProvider>
        <WinProvider>
          <Game initArray={starting} solvedArray={solved} />
        </WinProvider>
      </SudokuProvider>,
    )
    // there should be three unfilled cells
    cy.get('.game__cell:not(.game__cell--filled)').should('have.length', 3)

    cy.intercept('GET', '/times/*', {
      fixture: 'times.json',
    }).as('load')

    // take every unfilled cell in the array and fill it
    // with the solution
    cy.get('.game__cell').eq(0).click()
    cy.contains('.status__number', '1').click()
    cy.get('.game__cell').eq(1).click()
    cy.contains('.status__number', '4').click()
    cy.get('.game__cell').eq(2).click()
    cy.contains('.status__number', '5').click()
    //
    // then the overlay "You solved it" should be visible
    cy.contains('You solved it').should('be.visible')
    cy.wait('@load')
  })
})
```

## 11. cypress/teste2e.cy_1 (Browser Automation)

File: [Data/Test_Case/cypress/teste2e.cy_1.js](../../Data/Test_Case/cypress/teste2e.cy_1.js)

```js
describe("Test suite - conjunto de pruebas", () => {
    it("Validar pagina de inicio", () =>{
        cy.visit("http://localhost:3000")
        cy.get('.ml-auto.items-center > .flex').click()
        cy.get('#user').should('exist')
        cy.get('#password').should('exist')
        cy.get('.z-0').should('be.visible')
    })
    
    
})
```

## 12. playwright/csp.spec_3 (Browser Automation)

File: [Data/Test_Case/playwright/csp.spec_3.ts](../../Data/Test_Case/playwright/csp.spec_3.ts)

```ts
import { test, expect } from '@playwright/test';

test.describe('Content Security Policy', () => {

  test('page loads without CSP violations', async ({ page }) => {
    const violations: string[] = [];
    page.on('console', msg => {
      if (msg.text().includes('Content-Security-Policy') || msg.text().includes('CSP')) {
        violations.push(msg.text());
      }
    });
    page.on('pageerror', err => {
      violations.push(err.message);
    });

    await page.goto('/');
    await page.waitForSelector('[data-testid="items-container"]');

    // Give time for any async CSP violations
    await page.waitForTimeout(500);
    expect(violations).toHaveLength(0);
  });

});
```

## 13. playwright/qa.spec_4 (Browser Automation)

File: [Data/Test_Case/playwright/qa.spec_4.ts](../../Data/Test_Case/playwright/qa.spec_4.ts)

```ts
import { test, expect, waitForApp } from './fixtures/base.fixture';
import { mockApiRoutes } from './fixtures/api-mocks.fixture';

// ==========================================================================
// E2E: QA Metrics View
// Tests QA dashboard — test results, coverage, quality gates
// ==========================================================================

test.describe('QA View', () => {
  test.beforeEach(async ({ page }) => {
    await mockApiRoutes(page);
    await page.goto('/qa');
    await waitForApp(page);
  });

  test('should show coverage or chart elements', async ({ page }) => {
    const charts = page.locator(
      'svg, canvas, [class*="chart"], [class*="coverage"], [class*="progress"]'
    );
    const count = await charts.count();
    expect(count).toBeGreaterThanOrEqual(0);
  });
});
```

## 14. playwright/rss.spec_1 (Browser Automation)

File: [Data/Test_Case/playwright/rss.spec_1.ts](../../Data/Test_Case/playwright/rss.spec_1.ts)

```ts
import { expect, test } from "@playwright/test";
import { XMLValidator } from 'fast-xml-parser';

test("should have a link to the RSS feed", async ({ page }) => {
  await page.goto("/");

  const rss = await page.getByRole("link", { name: "RSS" });
  expect(rss).toBeTruthy();
});
```

## 15. playwright/umd.spec_1 (Browser Automation)

File: [Data/Test_Case/playwright/umd.spec_1.ts](../../Data/Test_Case/playwright/umd.spec_1.ts)

```ts
import { test, expect } from '@playwright/test';

test('exports as "globus"', async ({ page }) => {
  await page.goto('umd');
  await expect(page).toHaveTitle('@globus/sdk');

  expect(await page.evaluate(() => window.globus.logger)).toBeDefined();
  expect(await page.evaluate(() => window.globus.authorization)).toBeDefined();

  expect(await page.evaluate(() => window.globus)).toBeDefined();
  expect(await page.evaluate(() => window.globus.auth)).toBeDefined();
  expect(await page.evaluate(() => window.globus.transfer)).toBeDefined();
  expect(await page.evaluate(() => window.globus.search)).toBeDefined();
  expect(await page.evaluate(() => window.globus.flows)).toBeDefined();
  expect(await page.evaluate(() => window.globus.gcs)).toBeDefined();
  expect(await page.evaluate(() => window.globus.timers)).toBeDefined();
  expect(await page.evaluate(() => window.globus.compute)).toBeDefined();

  expect(await page.evaluate(() => window.globus.webapp)).toBeDefined();
});

/**
 * Basic E2E test to validate the creation of a AuthorizationManager and
 * its ability to initiate the OAuth flow.
 */
```

## 16. junit_spring/ContinentRepositoryTest (Integration)

File: [Data/Test_Case/junit_spring/ContinentRepositoryTest.java](../../Data/Test_Case/junit_spring/ContinentRepositoryTest.java)

```java
package com.example.sqlreports.populationReport;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.data.jdbc.DataJdbcTest;
import org.springframework.boot.test.autoconfigure.jdbc.AutoConfigureTestDatabase;
import org.springframework.boot.test.autoconfigure.orm.jpa.DataJpaTest;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.data.jdbc.repository.config.EnableJdbcRepositories;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.jdbc.Sql;

import java.math.BigDecimal;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

@SpringBootTest
@ActiveProfiles("test")
@Sql(scripts = "/test-data.sql") // Shared test data for countries and cities
class ContinentRepositoryTest {

    @Autowired
    private ContinentRepository continentRepository;

    @BeforeEach
    void setUp() {
        // Data is loaded via @Sql script
    }

    @Test
    void testFindPopulationInContinentFiltered() {
        List<Continent> result = continentRepository.findPopulationInContinentFiltered();

        assertNotNull(result);
        assertEquals(3, result.size()); // Assuming 3 continents in the test data

        Continent firstContinent = result.get(0);
        assertEquals("Asia", firstContinent.getContinent());
        assertEquals(5400000000L, firstContinent.getTotalPopulation().longValue()); // Use 'longValue()' for large numbers
        assertEquals(93000000L, firstContinent.getCityPopulation().longValue()); // Use 'longValue()'
        assertEquals("66.67%", firstContinent.getCityPercentage());
        assertEquals(900000000L, firstContinent.getRuralPopulation().longValue()); // Use 'longValue()'
        assertEquals("33.33%", firstContinent.getRuralPercentage());

        Continent secondContinent = result.get(1);
        assertEquals("Europe", secondContinent.getContinent());
        assertEquals(800000000L, secondContinent.getTotalPopulation().longValue()); // Use 'longValue()'
        assertEquals(500000000L, secondContinent.getCityPopulation().longValue()); // Use 'longValue()'
        assertEquals("62.50%", secondContinent.getCityPercentage());
        assertEquals(300000000L, secondContinent.getRuralPopulation().longValue()); // Use 'longValue()'
        assertEquals("37.50%", secondContinent.getRuralPercentage());
    }
}
```

## 17. junit_spring/DemoApplicationIntegrationTest (Integration)

File: [Data/Test_Case/junit_spring/DemoApplicationIntegrationTest.java](../../Data/Test_Case/junit_spring/DemoApplicationIntegrationTest.java)

```java
package com.baeldung;


import SpringBootTest.WebEnvironment;
import org.junit.Test;
import org.junit.runner.RunWith;
import org.springframework.boot.context.embedded.LocalServerPort;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.junit4.SpringJUnit4ClassRunner;
import org.springframework.web.client.RestTemplate;


@RunWith(SpringJUnit4ClassRunner.class)
@SpringBootTest(classes = { DemoApplication.class }, webEnvironment = WebEnvironment.RANDOM_PORT)
public class DemoApplicationIntegrationTest {
    private RestTemplate restTemplate;

    @LocalServerPort
    private int port;

    @Test
    public void contextLoads() {
        final String result = restTemplate.getForObject((("http://localhost:" + (port)) + "/"), String.class);
        assertThat(result).isEqualTo("Hello world");
    }
}
```

## 18. k6/Auth (Performance)

File: [Data/Test_Case/k6/Auth.js](../../Data/Test_Case/k6/Auth.js)

```js
import http from 'k6/http';
import { check } from 'k6';
import { Smoke } from "./options.js";

export let options = Smoke;

// export let options = {
//     vus: 1,            // 1 virtual user
//     iterations: 20,    // 20 requests in total
// };

export default function () {
    let url = 'https://dummyjson.com/auth/login';
    let payload = JSON.stringify({
        "username": "kminchelle",
        "password": "0lelplR"
    });

    let params = {
        headers: {
            'Content-Type': 'application/json',
        },
    };

    let res = http.post(url, payload, params);
    console.log(res.body);
    // Check if the status code returned is 200 (OK)
    check(res, {
        'status was 200': (r) => r.status == 200,
    });

    sleep(1);
}
```

## 19. k6/delete (Performance)

File: [Data/Test_Case/k6/delete.js](../../Data/Test_Case/k6/delete.js)

```js
import http from "k6/http";
import { check, sleep } from "k6";

const BASE_URL = __ENV.BASE_URL || "http://books-api.books-ai.svc.cluster.local";

const baseTitles = JSON.parse(open("./titles.json"));
const titles = [];
while (titles.length < 200) {
  titles.push(baseTitles[titles.length % baseTitles.length]);
}

export const options = {
  vus: 10,
  iterations: 60, // between 50 and 100 deletes per run
};

function randomItem() {
  return titles[Math.floor(Math.random() * titles.length)];
}

export default function () {
  const item = randomItem();
  // Try lookup to get an ISBN if present
  const lookup = http.get(`${BASE_URL}/books/title?title=${encodeURIComponent(item.title)}`);
  if (lookup.status === 200) {
    const body = lookup.json();
    const isbn = body?.isbn;
    if (isbn) {
      const res = http.del(`${BASE_URL}/books/${isbn}`);
      check(res, { "delete attempted": (r) => [200, 404].includes(r.status) });
    }
  }
  sleep(0.5);
}
```

## 20. jest_spec/opts.spec_2 (Unit)

File: [Data/Test_Case/jest_spec/opts.spec_2.js](../../Data/Test_Case/jest_spec/opts.spec_2.js)

```js
const { getSizes, getVariances, getSeed } = require('./opts');

describe('themer-wallpaper-trianglify options', () => {
  it('should parse a single resolution option', () => {
    expect(getSizes('200x200')).toEqual([{ h: 200, w: 200 }]);
  });
});
```

## 21. jest_spec/utils.spec_4 (Unit)

File: [Data/Test_Case/jest_spec/utils.spec_4.js](../../Data/Test_Case/jest_spec/utils.spec_4.js)

```js
'use strict'

const { expect } = require('chai')
const levenstein = require('./utils')

describe('Utils', () => {
  describe('Levenstein', () => {
    it('should calculate the distance between gmail.com & gnaul.com', () => {
      expect(levenstein('gmail.com', 'gnaul.com')).eq(2)
    })
  })
})
```

## 22. jest_test/configurationeditor.test_2 (Unit)

File: [Data/Test_Case/jest_test/configurationeditor.test_2.js](../../Data/Test_Case/jest_test/configurationeditor.test_2.js)

```js
'use strict';

/* jshint expr:true */

describe('Directive: configurationEditor', function() {

  // load the directive's module
  beforeEach(module('polestar'));

  var element,
    scope;

  beforeEach(module('polestar', function($provide) {
    var mock = {};
    $provide.value('Config', mock);
  }));

  beforeEach(inject(function($rootScope, $compile) {
    scope = $rootScope.$new();

    element = angular.element('<configuration-editor></configuration-editor>');
    element = $compile(element)(scope);
    scope.$digest();
  }));

  it('should attach config to scope', function() {
    var isolateScope = element.isolateScope();
    expect(isolateScope.Config).to.be.defined;
  });
});
```

## 23. jest_test/paths.test_2 (Unit)

File: [Data/Test_Case/jest_test/paths.test_2.js](../../Data/Test_Case/jest_test/paths.test_2.js)

```js
import {
  fileviewString,
  pullFileviewString,
  pullTreeviewString,
  treeviewString,
} from './paths'

describe('fileviewString', () => {
  it('returns a string', () => {
    expect(fileviewString({ owner: 'foo', repo: 'bar' })).toBe('foo/bar/blob')
  })
})
```

## 24. jest_test/vlSpecEditor.test (Unit)

File: [Data/Test_Case/jest_test/vlSpecEditor.test.js](../../Data/Test_Case/jest_test/vlSpecEditor.test.js)

```js
'use strict';

/* global vl:true */

describe('Directive: vlSpecEditor', function() {
  // load the directive's module
  beforeEach(module('polestar'));

  beforeEach(module('polestar', function($provide) {
    $provide.constant('vl', vl); // vl is loaded by karma

    // mock directive (trodrigues's answer in http://stackoverflow.com/questions/17533052)
    $provide.factory('uiZeroclipDirective', function() {return {};});
  }));



  var element,
    scope;

  beforeEach(module('polestar', function($provide) {
    var mock = {
      cleanSpec: {},
      shorthand: 'point.'
    };
    $provide.value('Spec', {chart: mock});
  }));

  beforeEach(inject(function($rootScope) {
    scope = $rootScope.$new();
  }));

  it('should show source code', inject(function($compile) {
    element = angular.element('<vl-spec-editor></vl-spec-editor>');
    element = $compile(element)(scope);
    scope.$digest();

    expect(element.find('.vlspec').val()).to.eql('{}');
    expect(element.find('.shorthand').val()).to.eql('point.');
  }));
});
```

## 25. junit_unit/ExampleJMockTest (Unit)

File: [Data/Test_Case/junit_unit/ExampleJMockTest.java](../../Data/Test_Case/junit_unit/ExampleJMockTest.java)

```java
package atunit.example;

import static org.junit.Assert.*;

import org.jmock.Expectations;
import org.jmock.Mockery;
import org.junit.Before;
import org.junit.Test;
import org.junit.runner.RunWith;

import atunit.*;
import atunit.example.subjects.*;

/**
 * This example demonstrates AtUnit's JMock integration.
 */
@RunWith(AtUnit.class)
@MockFramework(MockFramework.Option.JMOCK) // use JMock for mock objects
public class ExampleJMockTest {

	@Unit UserManagerImpl manager;
	User emptyUser;

	/*
	 * You must declare exactly one field of type (or assignable from type) Mockery.
	 */
	Mockery mockery;

	/*
	 * Fields annotated with @Mock are mocked and injected.  An exception will be thrown
	 * if the field type is not an interface.
	 * 
	 * A @Stub is just a @Mock which is ignored by JMock.
	 */
	@Mock UserDao dao;
	@Stub Logger log;

	
	@Before
	public void setUp() {
		manager = new UserManagerImpl(dao, log);
		emptyUser = new User();
	}
	
	@Test
	public void testGetUser() {
		mockery.checking(new Expectations() {{ 
			one (dao).load(with(equal(500)));
				will(returnValue(emptyUser));
		}});
		assertSame(emptyUser, manager.getUser(500));
	}
	

}
```

## 26. pytest_unit/DET_test_ (Unit)

File: [Data/Test_Case/pytest_unit/DET_test_.py](../../Data/Test_Case/pytest_unit/DET_test_.py)

```python
import numpy as np
from flojoy import OrderedPair, Matrix, Scalar


def test_DET(mock_flojoy_decorator):
    import DET

    array1 = np.eye(5)
    array2 = np.eye(9)
    array2.shape = (3, 3, 3, 3)

    try:
        element_a = Matrix(m=array1)
        res = DET.DET(default=element_a)
    except np.linalg.LinAlgError:
        element_a = Matrix(m=array2)
        res = DET.DET(default=element_a)

    # check that the outputs are one of the correct types.
    assert isinstance(res, Scalar | OrderedPair | Matrix)
```

## 27. pytest_unit/LOG_test__1 (Unit)

File: [Data/Test_Case/pytest_unit/LOG_test__1.py](../../Data/Test_Case/pytest_unit/LOG_test__1.py)

```python
import numpy as np
from flojoy import OrderedPair, Vector, Scalar


def test_LOG_Vector_Vector(mock_flojoy_decorator):
    import LOG

    x = Vector(v=np.arange(10, 20, 1))
    y = Vector(v=np.arange(20, 30, 1))
    res = LOG.LOG(a=x, b=[y], log_base="input")
    test = np.log(x.v)
    test /= np.log(y.v)

    np.testing.assert_allclose(res.v, test)
```

## 28. pytest_unit/POPULATE_test__1 (Unit)

File: [Data/Test_Case/pytest_unit/POPULATE_test__1.py](../../Data/Test_Case/pytest_unit/POPULATE_test__1.py)

```python
import numpy as np

from flojoy import Vector


def test_POPULATE_array_value_uniform(mock_flojoy_decorator):
    import POPULATE

    x = Vector(v=np.arange(0, 99, 2))
    res = POPULATE.POPULATE(
        default=x, distribution="uniform", lower_bound=0, upper_bound=1
    )
    assert np.all(res.x == x.v)
    assert np.all(res.y < 1)
    assert np.all(res.y > 0)
```

## 29. rtl/A.test_1 (Unit)

File: [Data/Test_Case/rtl/A.test_1.tsx](../../Data/Test_Case/rtl/A.test_1.tsx)

```tsx
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it } from 'vitest';
import A from './A';

it('should render a link', () => {
  render(<A data-testid="a.link">Link</A>);
  expect(screen.getByTestId('a.link')).toContainHTML('Link');
});
```

## 30. rtl/A.test_2 (Unit)

File: [Data/Test_Case/rtl/A.test_2.tsx](../../Data/Test_Case/rtl/A.test_2.tsx)

```tsx
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { expect, it } from 'vitest';
import A from './A';

it('should warn upon missing href', async () => {
  const mockedwarn = (o: string) => {
    expect(o).toEqual('missing href');
    return o;
  };
  console.warn = mockedwarn;
  render(<A>click link</A>);
});
```
